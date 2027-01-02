#!/usr/bin/env python3
"""Build the Rooibos test packages and run them headless under brs-node.

brs-node keeps every component a run creates until its process exits (about
23 MB a Player), so one process for the whole suite outgrows V8's default
heap. The specs run in shards instead (SHARDS): each a test package of its
own, built with bsconfig.tests.json and only its specs, and run in its own
brs-node process, TEST_JOBS at a time (default 4, at most the CPU count),
with a JS heap of HEAP_MB whatever the host: V8 sizes its default by the
host's memory, so a shard that fits in this machine's heap can die of heap
exhaustion on CI's smaller runner.

brs-cli exits 0 even when tests fail, so a shard passes only when it exits 0
within TIMEOUT seconds, reports "[Rooibos Result]: PASS" and no FAIL, and ran
at least one test. A shard that crashes or times out is reported with the
cause and the case it was running, and on GitHub Actions also as an error
annotation, since the job's log view can cut the output short. With
--junit a full run writes reports/junit.xml for scripts/update-goldens.sh.
Groups use separate reports and work directories. A report requires every
selected shard to produce one, failures included. Standard library only; run it
through scripts/test-headless.sh.
"""
import argparse
import concurrent.futures
import json
import os
import pathlib
import re
import shutil
import subprocess
import sys
import threading
import time
import xml.etree.ElementTree as ET

ROOT = pathlib.Path(__file__).resolve().parent.parent
TESTS = ROOT / "tests"
WORK = ROOT / "out" / "test-shards"
BASE_CONFIG = ROOT / "bsconfig.tests.json"
# The base config's spec entry, which each shard replaces with its own specs.
SPEC_ENTRY = {"src": "tests/**/*.spec.bs", "dest": "source/tests"}
TIMEOUT = 300
# The default heap on CI's 7 GB runner; every shard should pass at 1536.
HEAP_MB = 2048
KILL_AFTER = 10

# Each shard is a name and the paths under tests/ whose specs it runs: a
# directory or a spec file. A spec runs in the shard of the longest path that
# holds it, and every spec must have one. Peak memory follows the components
# a shard's specs create, so the specs that build players and detail pages
# are spread out; the longest shards come first.
SHARDS = [
    # The grid pagination specs take most of tests/catalog/'s wall time and
    # pushed the combined catalog shard past the 300 s CI timeout once the
    # episode-range specs joined it.
    ("catalog-grid", ["catalog/grid.spec.bs"]),
    ("catalog", ["catalog", "views/detailPersonalBack.spec.bs", "views/detailExtras.spec.bs", "views/detailBoxSet.spec.bs"]),
    ("playback", ["playback"]),
    ("player-captions", ["player/captions.spec.bs"]),
    # One process for both halves of the caption specs sat at its heap limit.
    ("player-caption-selection", ["player/captionSelection.spec.bs"]),
    ("detail-personal", ["views/detailPersonal.spec.bs"]),
    # The sidecar specs outgrew a shard shared with api and dev once the
    # sidecar lanes and retries arrived.
    ("player-sidecars", ["player/captionSidecars.spec.bs"]),
    ("player-caption-switching", ["player/captionSwitching.spec.bs"]),
    ("core", ["api", "deeplink", "dev", "memory", "nav", "platform"]),
    ("detail", ["views/detailScreen.spec.bs"]),
    # The small specs ran out of heap after the detail page's, with Live TV's
    # texts and the settings pages in one package.
    ("basics", ["onboarding", "storage", "theme", "util", "diagnostics", "smoke.spec.bs"]),
    # Keeping the detail views alive through the account tests exceeds the heap.
    ("detail-tracks", ["views/detailTracks.spec.bs"]),
    ("detail-edition", ["views/detailEdition.spec.bs"]),
    ("auth", ["auth"]),
    # Socket and pairing probes need a separate heap with the TV catalog, and
    # so do the player's phone and device specs.
    ("control", ["control"]),
    ("player-phone", ["player/remote.spec.bs"]),
    # A phone's channels open real pages and players.
    ("control-channels", ["control/channels.spec.bs"]),
    ("control-launches", ["control/channelLaunches.spec.bs"]),
    ("control-sleep", ["control/channelSleep.spec.bs"]),
    ("control-borrowed", ["control/borrowedChannels.spec.bs"]),
    ("device-channels", ["control/deviceChannels.spec.bs"]),
    ("device-tunes", ["control/deviceTunes.spec.bs"]),
    ("device-handoffs", ["control/deviceHandoffs.spec.bs"]),
    ("device-losses", ["control/deviceLosses.spec.bs"]),
    ("device-stops", ["control/deviceStops.spec.bs"]),
    ("player-channel-phone", ["player/channelPhone.spec.bs"]),
    ("tv-live-phone", ["tv/livePhone.spec.bs", "tv/sourcePlayer.spec.bs"]),
    # The combined catalog puts the views shard over its heap limit.
    ("view-components", ["views/components.spec.bs"]),
    # The pairing screens and dialogs push the views shard over its heap limit.
    ("views-accounts", ["views/accountsScreen.spec.bs", "views/firstRun.spec.bs",
                        "views/serversScreen.spec.bs", "views/signInNearbyHint.spec.bs"]),
    ("views", ["views"]),
    # The multi-episode row specs build detail pages; the views shard sat at
    # its heap limit without them.
    ("detail-ranges", ["views/detailEpisodeRange.spec.bs", "views/detailGaps.spec.bs"]),
    ("player", ["player"]),
    # These two groups construct a player for every rendition or track; the
    # native-subtitle specs tipped the shared shard over its heap once the
    # transport gained its menu buttons.
    ("player-tracks", ["player/hlsRenditions.spec.bs"]),
    ("player-native", ["player/nativeSubtitles.spec.bs", "player/paintedCaptions.spec.bs"]),
    # The player shard sat at its heap limit (it ran out at 1,900 MB before
    # the shared catalog arrived), and the catalog's larger tables tipped it
    # over on CI: the card overlay specs run on their own.
    ("player-overlays", ["player/overlays.spec.bs"]),
    # The catalog's error.* and home.section.* keys tipped the player shard
    # over again: the skip-credits specs run on their own too, and the
    # skip-recap specs beside them.
    # The preferences cache specs build players too, so they join this small shard.
    ("player-credits", ["player/skipCredits.spec.bs", "player/skipRecap.spec.bs", "player/preferencesCache.spec.bs"]),
    # The party player's specs outgrew the player shard's heap once main's
    # rendition and native-subtitle specs joined it.
    ("player-party", ["player/party.spec.bs"]),
    # The audio track, network, and next item specs build a player too, so
    # they join this shard rather than the player shard at its heap limit.
    ("player-remote", ["player/shuffle.spec.bs", "player/voice.spec.bs", "player/audioTrack.spec.bs", "player/network.spec.bs", "player/nextItem.spec.bs"]),
    # The Live TV strings tipped the sidecar and player shards over their
    # heap, so the sidecar switches and the server-ended specs run on their
    # own; the channel player's specs build players of their own too.
    ("player-ended", ["player/serverEnded.spec.bs"]),
    ("player-channel", ["player/channel.spec.bs"]),
    ("player-channel-next", ["player/channelNext.spec.bs"]),
    ("player-channel-versions", ["player/channelVersions.spec.bs"]),
    ("player-channel-preload", ["player/channelPreload.spec.bs", "player/channelPause.spec.bs"]),
    # The headless runner retains each channel player until the shard exits.
    ("player-lineup", ["player/channelLineup.spec.bs"]),
    ("player-steps", ["player/channelSteps.spec.bs"]),
    # The rows and buttons of a film or an episode; each case builds a player.
    ("player-hud", ["player/hud.spec.bs"]),
    ("player-channel-rows", ["player/channelRows.spec.bs"]),
    ("player-programs", ["player/channelProgramChange.spec.bs", "player/filmBack.spec.bs"]),
    ("player-logo", ["player/channelLogo.spec.bs"]),
    # The runner retains every Settings page a case opens.
    ("settings-always-on", ["settings/alwaysOn.spec.bs"]),
    ("screens", ["library", "people", "personal", "search", "calendar"]),
    # With the screens above, the settings specs sat at the heap limit.
    ("settings", ["settings"]),
    # The runner retains every Settings page a case opens.
    ("settings-subtitles", ["settings/subtitles.spec.bs"]),
    # Home's screens and the row page outgrew the screens shard's heap on CI.
    ("home", ["home"]),
    # Home's On Now rows build a page per case and tipped it over again.
    ("home-tv", ["home/tvRows.spec.bs"]),
    # Requests' pure logic and screens (source/requests/, components/screens/requests/).
    ("requests", ["requests"]),
    # Watch Party's room logic (source/watchparty/) and its room Task.
    ("watchparty", ["watchparty"]),
    # TV channels' pure logic (source/tv/).
    ("tv", ["tv"]),
    # The runner retains the Live TV screens until the process exits.
    # Keep initial loads and paging apart from actions and refreshes.
    ("tv-guide", ["tv/guideScreen.spec.bs"]),
    ("tv-guide-actions", ["tv/guideActions.spec.bs"]),
    ("tv-on-now", ["tv/onNowScreen.spec.bs"]),
    ("tv-on-now-refresh", ["tv/onNowRefresh.spec.bs"]),
    # The live player, held keys and what the lists show open a page per case.
    ("tv-live", ["tv/liveSession.spec.bs"]),
    ("tv-live-trouble", ["tv/liveTrouble.spec.bs"]),
    ("tv-live-pause", ["tv/livePause.spec.bs"]),
    ("tv-live-offline", ["tv/liveOffline.spec.bs"]),
    ("tv-live-controls", ["tv/liveControls.spec.bs"]),
    ("tv-opening", ["tv/opening.spec.bs"]),
    ("tv-marks", ["tv/marks.spec.bs", "tv/programDetails.spec.bs"]),
    ("tv-search", ["tv/searchPartial.spec.bs", "tv/guideFocus.spec.bs"]),
    ("tv-live-changes", ["tv/liveChanges.spec.bs"]),
    ("tv-live-uneven", ["tv/liveUneven.spec.bs"]),
    ("tv-live-stall", ["tv/liveStall.spec.bs"]),
    ("tv-live-hevc", ["tv/liveHevc.spec.bs"]),
    ("tv-live-hevc-errors", ["tv/liveHevcErrors.spec.bs"]),
    ("tv-live-steps", ["tv/liveSteps.spec.bs"]),
    ("tv-live-lists", ["tv/liveLists.spec.bs"]),
    ("tv-channel-list", ["tv/channelList.spec.bs"]),
    ("tv-lists", ["tv/keyRepeat.spec.bs", "tv/listing.spec.bs"]),
    ("tv-access", ["tv/access.spec.bs"]),
    ("tv-search-page", ["tv/searchPage.spec.bs"]),
    ("tv-search-buttons", ["tv/searchButtons.spec.bs"]),
    ("tv-search-choice", ["tv/searchChoice.spec.bs"]),
    ("tv-live-remote", ["tv/liveRemote.spec.bs"]),
    ("tv-live-rewind", ["tv/liveRewindBar.spec.bs"]),
    ("tv-live-handover", ["tv/liveHandover.spec.bs", "tv/liveListing.spec.bs"]),
    ("tv-panels", ["tv/panels.spec.bs", "tv/logoTints.spec.bs", "tv/heldOk.spec.bs"]),
    ("tv-live-ends", ["tv/liveEnds.spec.bs", "tv/liveSpeech.spec.bs"]),
    # The Explore all and Home layout specs build a full Home page each, and
    # tipped the home shard over its heap on CI.
    ("home-rows", ["home/exploreAll.spec.bs"]),
]


def specs_by_shard():
    """{ shard: [spec paths relative to tests/] }, or exits naming a spec in
    no shard, a path in two, or a path that holds no spec."""
    paths = {}
    for name, entries in SHARDS:
        for entry in entries:
            if entry in paths:
                sys.exit(f"tests/{entry} is in shards {paths[entry]} and {name} (scripts/test-headless.py)")
            paths[entry] = name
    used = set()
    out = {name: [] for name, _ in SHARDS}
    for spec in sorted(p.relative_to(TESTS).as_posix() for p in TESTS.rglob("*.spec.bs")):
        holders = [entry for entry in paths if spec == entry or spec.startswith(entry + "/")]
        if not holders:
            sys.exit(f"tests/{spec} is in no shard; add it to SHARDS in scripts/test-headless.py")
        entry = max(holders, key=len)
        used.add(entry)
        out[paths[entry]].append(spec)
    unused = sorted(set(paths) - used)
    if unused:
        sys.exit(f"no spec runs from tests/{unused[0]}; update SHARDS in scripts/test-headless.py")
    return out


def write_config(base, directory, specs):
    """A bsconfig for the shard: the test config base with only its specs."""
    files = []
    for entry in base["files"]:
        if entry == SPEC_ENTRY:
            files.extend({"src": f"tests/{spec}", "dest": f"source/tests/{spec}"} for spec in specs)
        else:
            files.append(entry)
    config = {
        "extends": str(BASE_CONFIG),
        "rootDir": str(ROOT),
        "files": files,
        "stagingDir": str(directory / "staging"),
        "outFile": str(directory / "tests.zip"),
    }
    path = directory / "bsconfig.json"
    path.parent.mkdir(parents=True)
    path.write_text(json.dumps(config, indent=4) + "\n")
    return path


def run(command, log, cwd=ROOT, timeout=None, env=None):
    """Runs command in cwd with its output in log; returns its status, or None
    when it outlived timeout and was stopped."""
    with open(log, "wb") as out:
        process = subprocess.Popen(command, cwd=cwd, env=env, stdout=out, stderr=subprocess.STDOUT)
        try:
            return process.wait(timeout=timeout)
        except subprocess.TimeoutExpired:
            process.terminate()
            try:
                process.wait(timeout=KILL_AFTER)
            except subprocess.TimeoutExpired:
                process.kill()
                process.wait()
            return None


def report_of(text):
    """The JUnit report in a run's output, or None. It can span lines (a
    crash's stack trace), so it runs from <?xml through </testsuites>."""
    start = re.search(r"^<\?xml", text, re.M)
    if not start:
        return None
    end = text.find("</testsuites>", start.start())
    if end < 0:
        return None
    try:
        return ET.fromstring(text[start.start():end + len("</testsuites>")])
    except ET.ParseError:
        return None


def crash_of(text):
    """Why a run stopped short and the case it was in, as a phrase, or ''."""
    cause = re.findall(r"^\[host\] App worker error: (.*)$|^(FATAL ERROR: .*)$", text, re.M)
    case = re.findall(r"^\s*Location: \S*?/(tests/\S+)\s*$", text, re.M)
    parts = [next(c for c in cause[-1] if c)] if cause else []
    if case:
        parts.append(f"in {case[-1]}")
    return ": " + ", ".join(parts) if parts else ""


def count(text, label):
    found = re.findall(rf"^\s*{label}:\s*(\d+)\s*$", text, re.M)
    return int(found[-1]) if found else 0


def run_shard(base, name, entries, specs, printed, directory):
    started = time.monotonic()
    config = write_config(base, directory, specs)
    shard = {"name": name, "tests": 0, "passed": 0, "failure": None, "report": None}
    build_log = directory / "build.log"
    log = directory / "run.log"
    if run([str(ROOT / "node_modules/.bin/bsc"), "--project", str(config)], build_log) != 0:
        shard["failure"] = "the build failed"
        output = build_log.read_text(errors="replace")
    else:
        # In the shard's directory: a request cut short by the timeout
        # leaves brs-node's temporary file in the working directory.
        env = dict(os.environ, NODE_OPTIONS=f"{os.environ.get('NODE_OPTIONS', '')} --max-old-space-size={HEAP_MB}".strip())
        status = run([str(ROOT / "node_modules/.bin/brs-cli"), str(directory / "tests.zip")], log, directory, TIMEOUT, env)
        output = log.read_text(errors="replace")
        shard["report"] = report_of(output)
        shard["tests"] = count(output, "Total")
        shard["passed"] = count(output, "Passed")
        if status is None:
            shard["failure"] = f"timed out after {TIMEOUT} seconds{crash_of(output)}"
        elif status != 0:
            shard["failure"] = f"brs-cli exited {status}{crash_of(output)}"
        elif "[Rooibos Result]: FAIL" in output:
            shard["failure"] = "Rooibos reported FAIL"
        elif "[Rooibos Result]: PASS" not in output:
            shard["failure"] = "Rooibos reported no result"
        elif shard["tests"] == 0:
            shard["failure"] = "no tests ran"
    shard["seconds"] = time.monotonic() - started
    with printed:
        print(f"==> shard {name}: {len(specs)} spec files from {', '.join('tests/' + entry for entry in entries)}", flush=True)
        sys.stdout.write(output)
        print(f"<== shard {name}: {shard['failure'] or 'PASS'}", flush=True)
    return shard


def merge(shards):
    """The shards' reports as one <testsuites>, with the first's properties."""
    merged = ET.Element("testsuites")
    properties = shards[0]["report"].find("properties")
    if properties is not None:
        merged.append(properties)
    for shard in shards:
        for suite in shard["report"].findall("testsuite"):
            merged.append(suite)
    return ET.ElementTree(merged)


def main(args):
    parser = argparse.ArgumentParser(prog="scripts/test-headless.sh")
    parser.add_argument("--junit", action="store_true")
    parser.add_argument("--group", metavar="INDEX/TOTAL", default="1/1",
                        help="run one group of shards, starting at 1")
    options = parser.parse_args(args)
    try:
        index, total = map(int, options.group.split("/"))
    except ValueError:
        parser.error("--group expects INDEX/TOTAL")
    if not 1 <= index <= total <= len(SHARDS):
        parser.error(f"--group requires 1 <= INDEX <= TOTAL <= {len(SHARDS)}")
    jobs = max(1, int(os.environ.get("TEST_JOBS") or min(4, os.cpu_count() or 1)))
    # Validate the entire plan before dividing the shards among runners.
    plan = specs_by_shard()
    selected = SHARDS[index - 1::total]
    base = json.loads(BASE_CONFIG.read_text())
    if SPEC_ENTRY not in base["files"]:
        sys.exit(f"{BASE_CONFIG.name} no longer lists {SPEC_ENTRY}; update scripts/test-headless.py")
    # Only a full run may replace the output read by update-goldens.sh.
    suffix = f"-{index}-of-{total}" if total > 1 else ""
    work = WORK.with_name(WORK.name + suffix)
    shutil.rmtree(work, ignore_errors=True)
    printed = threading.Lock()
    with concurrent.futures.ThreadPoolExecutor(max_workers=jobs) as pool:
        futures = [pool.submit(run_shard, base, name, entries, plan[name], printed, work / name)
                   for name, entries in selected]
        shards = [future.result() for future in futures]

    print("\nshard            tests   passed  seconds  result")
    for shard in shards:
        print(f"{shard['name']:<16} {shard['tests']:>5}  {shard['passed']:>7}  {shard['seconds']:>7.1f}  {shard['failure'] or 'PASS'}")
    print(f"{'all':<16} {sum(s['tests'] for s in shards):>5}  {sum(s['passed'] for s in shards):>7}", flush=True)

    failed = [shard for shard in shards if shard["failure"]]
    if failed:
        print("headless tests failed: " + "; ".join(f"{s['name']} ({s['failure']})" for s in failed), file=sys.stderr)
        if os.environ.get("GITHUB_ACTIONS") == "true":
            for shard in failed:
                print(f"::error title=headless shard {shard['name']}::{shard['failure']}", flush=True)
    if options.junit:
        missing = [shard["name"] for shard in shards if shard["report"] is None]
        if missing:
            print(f"no complete JUnit report from shard {', '.join(missing)}", file=sys.stderr)
            return 1
        reports = ROOT / "reports"
        reports.mkdir(exist_ok=True)
        report = reports / f"junit{suffix}.xml"
        pending = report.with_suffix(".xml.tmp")
        merge(shards).write(pending, encoding="UTF-8", xml_declaration=True)
        pending.replace(report)
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
