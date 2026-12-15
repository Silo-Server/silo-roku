# Silo Roku

Native Roku client for the [Silo](https://github.com/Silo-Server/silo-server)
self-hosted media server: sign in, browse your movies and shows, and play them
with server-planned direct play, remux, or transcode.

> **Status:** Pre-release; not yet submitted to Roku. The app signs in to a
> Silo server, browses, searches, and plays movies and TV through playback
> protocol v3. Every build runs companion sign-in and, since decision D-7 in
> [`implementation-assumptions.md`](docs/implementation-assumptions.md), the
> SiloControl receiver.
> Hardware testing so far used a Roku TV and a Roku Ultra, nearly all of it
> in development builds; [`release-checklist.md`](docs/release-checklist.md)
> lists what still blocks a beta.

## Table of contents

- [What's inside](#whats-inside)
- [Install](#install)
- [Features](#features)
- [Layout](#layout)
- [Prerequisites](#prerequisites)
- [Build and sideload](#build-and-sideload)
- [Testing](#testing)
- [Documentation](#documentation)
- [Contributing](#contributing)
- [License and trademarks](#license-and-trademarks)

## What's inside

| | |
|---|---|
| **Platform** | Roku OS, FHD (1920×1080) layout scaled for HD models |
| **Language / UI** | BrightScript and BrighterScript · Roku SceneGraph |
| **Playback** | Roku `Video` node driven by Silo playback protocol v3 over `/api/v2` |
| **Tests** | Rooibos specs, run headless under brs-node |
| **Tooling** | Node.js 22 · bsc and bslint · Roku Static Analysis |
| **Platform floor** | `rsg_version=1.3`, minimum firmware 15.1.0 (set on the Developer Dashboard) |

The server owns the library, metadata, playback decisions, and auth. The
client renders what the server returns and plays the plan it chooses.

## Install

The app is not in the Roku Channel Store yet. Each tester build on the
[Releases page](https://github.com/Silo-Server/silo-roku/releases) includes a
zip you can sideload onto a Roku in Developer Mode from a web browser:
[`docs/sideloading.md`](docs/sideloading.md) walks through it. To build it
yourself, see [Build and sideload](#build-and-sideload).

## Features

The first public release covers what a viewer needs to find something and
watch it. [`docs/spec.md`](docs/spec.md) section 3 has the full scope.

- **Setup and accounts.** Pair a Silo phone using the setup QR or nearby
  discovery, or choose **Use the remote** to enter a server. Sign in with a
  password or device code. Save several accounts, review invitations to
  this TV and choose a profile with its own PIN and child restrictions.
  See [companion pairing](docs/companion-pairing.md) for Sync and relay setup.
- **Browse:** Home from the server's sections (including Continue Watching
  and Next Up), Movies and Series library tabs with Recommended rows and a
  Browse grid with sort, filters, and an alphabet rail, read-only
  Collections, For You, Calendar, Requests, Search, movie and series detail
  pages, and person pages.
- **Playback:** direct play, remux, or transcode as the server plans it, with
  audio and subtitle selection, resume, and Up Next.
- **Roku integration:** deep links for movies, episodes, series, and
  seasons, and the SiloControl receiver, so a Silo phone app can act as a
  remote and hand playback off to the TV.
- **Diagnostics:** Adults can send a redacted log to Silo Diagnostics from
  Settings or from the prompt after a crash on an adult profile.

## Layout

```text
components/      SceneGraph components and their BrightScript controllers
source/          Entry point and non-visual BrightScript modules
images/          Packaged Roku artwork
fonts/           Subset Inter TTFs with their license and SOURCE
locale/          Localized strings
tests/           Rooibos specs, mirroring source/ paths
scripts/         Build, sideload, signing, device, and asset scripts
docs/            Product and architecture documentation
manifest         Roku package manifest
```

## Prerequisites

- Node.js 22 (`.nvmrc`) and Python 3
- A Roku in Developer Mode that this machine (or a relay host with curl and
  Python 3) can reach on ports 80 and 8060
- A running Silo server for sign-in, browsing, and playback

## Build and sideload

1. Enable Developer Mode on the Roku: with the remote, press Home three times,
   Up twice, then Right, Left, Right, Left, Right. Enable the installer, accept
   the SDK license, and set a password. The username is always `rokudev`.
2. Copy `.env.example` to `.env` and set `ROKU_HOST` and `ROKU_PASSWORD`. If
   this machine cannot reach the Roku, set `ROKU_DEPLOY_VIA` to a command that
   runs a shell command on a host that can (for example an SSH wrapper).
3. Install the tooling and sideload:

```sh
npm ci
npm run lint           # BrighterScript and bslint validation, no package
npm run sideload       # build out/silo-roku.zip and install it as the dev app
npm run sideload:dev   # the dev build, with the diagnostic screen and dev tools
npm run console        # stream the BrightScript debug console (port 8085)
npm run roku -- key Home   # drive the device over ECP
```

`npm run build`, `build:beta`, `build:perf`, and `build:dev` make the four
package variants in `out/`. Sideloading replaces the device's single
developer app slot, and sideloaded builds are not release evidence.

## Testing

```sh
npm test               # Rooibos specs, headless under brs-node, in shards
npm run format:check   # brighterscript-formatter check (npm run format rewrites)
npm run ci             # the pull request checks: lint, format, build, size,
                       # hygiene, Static Analysis, contract, and tests
```

Static Analysis needs Java 25 and unzip. Headless results are not device
evidence; `scripts/device-check.sh` runs the cold-launch, performance, and
deep-link checks on a real Roku.

## Documentation

- [`docs/development.md`](docs/development.md): the full development
  procedure: build variants, theme and navigation internals, the test
  shards, CI checks, signed packages, remote control, deep links,
  diagnostics, SiloControl, and the device check
- [`docs/spec.md`](docs/spec.md): the client specification (scope,
  architecture, Silo API use, playback, certification risks)
- [`docs/implementation-plan.md`](docs/implementation-plan.md) and
  [`docs/implementation-assumptions.md`](docs/implementation-assumptions.md)
- [`docs/release-checklist.md`](docs/release-checklist.md) and
  [`docs/hardware-evidence.md`](docs/hardware-evidence.md)
- [`docs/silocontrol.md`](docs/silocontrol.md) and
  [`docs/companion-pairing.md`](docs/companion-pairing.md)

## Contributing

Right now, the most helpful way to contribute is a clear, accurate issue. We
implement and review changes through our own workflow, and pull request volume
has outgrown what we can review carefully, so a good issue usually helps us
more than a pull request.

Feature ideas go in
[Discussions → Ideas](https://github.com/Silo-Server/silo-roku/discussions/categories/ideas),
not issues. Search first and upvote an existing idea rather than repeating it.
Maintainers open an issue for an idea when they plan to build it.

Everyone follows the [parity](#cross-client-parity) and [evidence](#evidence)
requirements and fills in the [PR template](.github/PULL_REQUEST_TEMPLATE.md),
including the AI disclosure. Authors with triage or higher access can skip
the eligibility rules.

### Contributor eligibility

These rules apply to authors without triage or higher access.

- You need a merged pull request in a Silo repository or a maintainer’s
  invitation. Until you have a merged pull request, the workflow closes new
  submissions automatically. The inviting maintainer can reopen yours.
- For a feature (`feat`), propose the idea in Discussions → Ideas first.
  In the pull request description, link an issue in this repository that
  a maintainer has labeled `accepted`.
- Open the pull request ready for review. The workflow closes drafts,
  including pull requests converted to drafts.
- If the `Evidence` check still needs evidence after 24 hours, the workflow
  closes the pull request. The clock starts when the PR opens. It restarts
  when a maintainer reopens it or someone marks it ready for review.
  Reopening your own PR as a contributor does not reset the clock.

If the workflow closes your pull request, link it from the bug report or
feature idea. Once you meet the requirements, ask a maintainer to reopen it.

### Cross-client parity

For behavior users can observe, check Apple, Android, Roku and Web. Explain which
clients already behave correctly, differ by design or fall outside scope.
When opening the pull request, search each affected client’s issues.
Update an existing report or file one for each gap. Use
`Parity: <behavior> (from Silo-Server/silo-roku#NNN)` and link the pull request
and implementation. When you can build and verify the change and that
repository permits it, open a linked pull request there too.

For agents, permission to open the original pull request covers parity
issues unless the developer limits publication. Open additional pull
requests only when the developer or an authorized workflow covers them.

Record each issue, pull request or reason for exclusion on `Other clients:`.
Use `Other clients: N/A (no client-visible change)` when appropriate.

### Evidence

Show how the change works so reviewers can verify it without building the branch.

- **A change users can see:** before-and-after screenshots of the same screen
  with the same data, taken on a Roku device, and a short recording when motion,
  timing, or focus matters. After a sideload, `npm run roku -- screenshot`
  captures the screen. Name the Roku model, Roku OS version, and build for each
  capture.
- **A change nothing shows:** the steps you ran, the build or commit, and
  trimmed test or lint results in a fenced code block or private evidence link.

Attach evidence under the pull request's Evidence heading, cropping or blurring
server addresses, account names, and personal library contents, since GitHub is
public. Or publish it to [evidence.siloserver.org](https://evidence.siloserver.org/),
where only you and Silo maintainers can open it after signing in with GitHub:
upload from the Details link of the pull request's `Evidence` check, or run
`npx @silo-server/evidence publish <folder> --pr <number>` (Node.js 22 or later,
after `npx @silo-server/evidence login`), then write
`Evidence: https://evidence.siloserver.org/r/silo-roku/pr-<number>/` under the
Evidence heading. A maintainer can waive evidence with the `evidence-not-needed`
label, for example for an automated dependency update.

## License and trademarks

Silo Roku is licensed under `AGPL-3.0-or-later`. See [LICENSE](LICENSE).

The **Silo name, logo, and wordmark are trademarks of Silo Media L.L.C.** and
are **not** covered by the AGPL. You're free to fork and redistribute the code,
but forks and redistributions must not use the Silo brand as their identity and
must remove or replace the brand assets. Publishing a Silo-branded app to an app
store requires written permission. See [TRADEMARK.md](TRADEMARK.md) for what's
permitted — including referential use like "compatible with Silo."
