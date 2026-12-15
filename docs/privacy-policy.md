# Silo for Roku privacy policy

> **DRAFT. Not published and not reviewed.** The project owner must review
> this text, fill in the bracketed placeholders, and resolve the findings in
> the last section before it is published or given to Roku. It is not legal
> advice. Written 2026-10-22 against integration commit `f1d9d9b`; the
> behaviour it describes was read from the code (`source/`, `components/`)
> and must be checked again before each release.

**Effective date:** [to be set on publication]

**Publisher:** [the project owner's legal name and contact address]

## Summary

Silo for Roku is an app for watching your own movies and TV from a Silo
server. Silo is self-hosted: you, or someone you trust, run the server, and
you can choose it using a phone or enter its address with the remote.

- The Silo server you choose receives your sign-in details, what you browse
  and search for, and what you watch. **Try the demo** connects to the public
  demo server at `https://demo.siloserver.org`. The app can request video
  and images from hosts the server names.
- While the server address form is open, the app listens for Silo servers
  advertised on your local Wi‑Fi network (`_silo._tcp.local`) and makes
  unauthenticated identity and server-name checks only to private/link-local
  IPv4 addresses on your LAN before you pick a server. It sends no account
  credentials during discovery.
- The setup and sign-in screens contact a pairing relay to make the QR
  available. With Sync enabled, the TV also checks an inbox for invitations
  and removals. See “Phone setup and Sync” below.
- The app contains no analytics, advertising or tracking software. It sends
  diagnostic reports only when you choose to send one.
- The TV stores logins, saved server addresses, profiles and pairing data.
  It never saves your password or PIN. A remote removal ends access on the
  TV and can leave a pending request to sign out on the server.

## Who handles your data

- **Your Silo server's operator** decides what the server records and keeps:
  your account, profiles, watch history and resume points, the list of
  signed-in devices, and server logs. That may be you, a member of your
  household, or someone else who runs a server for you. Ask them how they
  handle data. This policy covers only what the Roku app does.
- **Roku** runs the device and its operating system. Roku's own collection is
  covered by Roku's privacy policy, not this one (see "Roku" below).
- **The pairing relay and Sync store operators** handle the encrypted
  messages described below. The Silo project provides the default relay
  and store. Your setup can use other operators.
- **Silo Diagnostics** receives reports that you choose to send.

## What the app stores on your Roku

The app keeps its sign-ins in Roku's registry, readable only by apps signed
with this app's developer key. One area holds device settings and another
holds saved accounts and Sync data.

| Item | Why |
| --- | --- |
| The Silo server address you chose, and the server's name once the app has read it | To connect to it at each launch, and to name it in the server list |
| Up to seven other Silo servers you saved, each with the same items as the server in use (its address and name, account identifier, tokens, remembered profile, and profile tokens) and when you last used it | To switch back to one without signing in again. A paired server can also receive requests to list profiles, renew its login, verify a profile PIN or end its session |
| An installation ID: a random identifier the app makes once on this device | Your server lists this device as one of your signed-in devices with it. It is not the Roku serial number, the Roku advertising ID, or your Roku account |
| Your account identifier, username and saved profiles, including names and profile identifiers | To show the account list and profile picker and recognize a shared profile |
| A separate random identifier for each TV pairing, server and account references, and the time the account joined | To distinguish a phone pairing from other logins and apply removals to the right account |
| Relay settings, inbox address, keys, spare approval secrets, pending invitations and removal records | To read and respond to invitations and resume work after a restart |
| The access and refresh tokens your server issued at sign-in, and when they expire | To keep you signed in |
| The profile last chosen on this device | To reopen it at launch |
| Up to six profile tokens your server issued after a correct PIN | So a PIN-locked profile does not ask for its PIN every time |

A third area holds what diagnostics reports need: the pseudonymous
installation credential Silo Diagnostics issued to this device (not your
Silo installation ID), the IDs and references of the last five reports you
sent, so you can delete them, and a note of the last unexpected exit you
already reported or declined.

The app does **not** store your password or PIN. Your server keeps your watch
progress and settings.

While it runs, the app also writes short-lived files to the Roku's temporary
storage: server responses while they download (deleted once read),
downloaded subtitle files (at most a few, deleted as playback moves on), and
playback requests in transit. Roku clears this storage when the app exits.
The app keeps the artwork it displays in memory.

The app also keeps a diagnostics log of this launch and the one before it
in Roku's cache storage (`cachefs:`), at most about 1 MB per launch, so a
report about a crash can include what happened before it. It holds the
lines described under "To Silo Diagnostics", with the same parts removed.
Roku clears this storage when the device restarts or needs the space; the
app replaces the older launch's log at each start. The log leaves the
device only in a report you send.

## What the app sends, and where

### To your Silo server

Each server receives requests for its own accounts.

- **Setup:** a check of the server's version, sent before any credential.
- **Sign-in:** your username and password as you type them, and the device
  details below. The PIN of a PIN-locked profile is sent to the server to be
  checked and is never kept. When you select a shared profile, each paired
  server with a matching protected profile can receive that PIN once to
  check it for its own account.
- **With every request:** the app's name ("Silo Roku"), version, build, and
  release channel. Signed-in requests also carry your sign-in token, the
  chosen profile and its PIN token, the installation or pairing ID, the
  device platform ("roku"), and the Roku model's name (for example
  "Roku Ultra"), not a name you gave the device.
- **Browsing and searching:** what you open and the words you search for.
  When you start the app from a Roku link to a title, the link's title ID is
  looked up on your server.
- **Playback.** These are the only reports the app makes about viewing, and
  they exist so your server can stream the title and remember where you
  stopped:
  - the start of each title: which title and version, the profile, the start
    position, your audio, subtitle, and quality choices, and a description of
    what this Roku can play (model number and maker, Roku OS version, screen
    resolution, whether the TV supports HDR, and which video and audio
    formats it decodes);
  - your position, and whether you paused, every 10 seconds while a title is
    open, and your final position when you stop;
  - requests to change tracks, quality, or position, and, when playback
    fails, a short description of the failure with any credentials and
    signed addresses removed;
  - three playback events: the first frame shown (with how long it took),
    a failed stream, and a playback error.
- **Signing out:** a request to end the session on the server.

### Phone setup and Sync

While the TV offers setup by phone, it advertises its name and pairing
details on the local network and contacts the pairing relay. The default
is `https://pair.siloserver.org`. The setup QR lets the phone and TV encrypt
their messages, whether they connect directly or through the relay. The
relay sees connection information such as the IP address and timing.
The separate nearby discovery method on Roku uses plain TCP. Someone on
the same network could read those messages, including an inbox key.
Use the setup QR on a network you do not trust.

A phone can give the TV an inbox on a Sync store, by default
`https://syncstore.siloserver.org`. The TV checks it at launch and on
return, and retries pending work. The store receives an inbox identifier,
proof of access and encrypted messages. It can see connection information.
Your Silo server sends account tokens directly to the TV. With an ordinary
HTTP login anyone who can observe that traffic could read the tokens.

A removal applies to that pairing and account. The TV keeps enough session
information to retry a failed sign-out. Other saved accounts keep their
own logins. Signing out of one account can leave the inbox on the TV for
later invitations.

### To media and image hosts your server names

- Video and subtitles normally come from your server. Your server may
  instead send video from a separate streaming server its operator set up
  (a proxy node). Those requests carry no account credentials, only the
  signed address your server issued.
- Posters, backgrounds, logos, and scrub-preview images load from the
  addresses your server's responses give. These may be your server or a
  storage service it uses. Image requests carry no account credentials.

### To Roku

- The app tells the Roku operating system when it finishes launching and when
  a sign-in or profile screen opens and closes. Roku requires these signals
  to measure launch time; they carry no account or viewing details. Whether
  Roku sends them anywhere is up to Roku.
- If you use voice entry on Roku's keyboard, Roku turns your speech into text
  under Roku's privacy policy. The app receives only the text.
- The app reads and changes Roku's own caption setting when you turn captions
  on or off in the app.

### To Silo Diagnostics, when you send a report

Silo Diagnostics is a service the Silo project runs to help fix problems in
the app. The app sends it a report only when you choose to: from Settings >
Diagnostics > Send Diagnostics Now, or by choosing Send Report when the app
asks after it closed unexpectedly. Each time it first shows what a report
contains. Choosing Don't Send, or Back, sends nothing.

- **Who you are to it:** the first report registers this device with a
  pseudonymous credential that Silo Diagnostics issues. It is not linked to
  your Silo account, your server, or your Roku account.
- **What a report contains:** the app's version and build; the Roku OS
  version; the device maker and model; the display's type, resolution, and
  HDR support; which audio and video formats the device decodes; the
  language and country set on the Roku; the app's memory limits and use;
  whether the device is on Wi-Fi or Ethernet; how the previous launch ended
  (Roku's exit reason and time, and the last line Roku wrote to its console);
  and the app's log of this launch and the one before it. The log records
  what the app did: the screens it opened, the server requests it made
  (method, path, status, and timing), playback states, media segment timing
  and bitrates, the memory level, and errors.
- **What is removed first:** the app rewrites each line before it is stored
  so that it carries no username, email, profile, account, server address,
  IP or MAC address, title or library ID, session or request ID, token, PIN,
  or signed address. Text a server sent, such as an error message, is
  rewritten the same way. Silo Diagnostics also checks each report and flags
  anything that still looks like one of these.
- **What is never in a report:** your password, PIN, or sign-in tokens; your
  playback session IDs; the Roku serial number, advertising ID, or device
  name you chose; and your Wi-Fi network's name.
- **How long it is kept:** up to 30 days. Settings > Diagnostics > Delete
  Sent Reports asks Silo Diagnostics to delete the reports this device sent;
  their reference IDs then stop working.

### What the app never does

- It contains no analytics, advertising or tracking software.
- It does not read the Roku advertising ID or the device serial number, and it
  uses no Roku billing. During on-device sign-in, Roku's Request for Information
  prompt may ask whether to pre-fill your Roku account email into the sign-in
  form; if you approve it, the address is kept only in memory in the form and
  sent only to the Silo server you choose to sign in to.
- It attaches your sign-in token and profile details only to requests
  addressed to the server that issued them.
  Roku follows a server's redirects on its own, so a server set up to
  redirect those requests to another host would pass them on; Silo servers
  are expected not to.
- It uploads logs only inside a diagnostics report you choose to send.
  Otherwise its messages stay on the Roku: in the local debug console, with
  tokens, PINs, and signed addresses removed, and in the diagnostics log
  described above.

## Signing out, changing servers, and removing the app

| Action | What the app clears | What stays |
| --- | --- | --- |
| Sign out | Sign-in tokens, profile PIN tokens, the account identifier, and the remembered profile, even if the server cannot be reached. If a title was playing, the app first waits up to 10 seconds to send its final position with the old sign-in; anything still unsent is discarded, never sent with another sign-in | The server address and the installation ID, so you can sign in again |
| Removal through Sync | The matching login and its profile proofs stop working on this TV | Other logins, removal history and any outstanding server logout |
| Change server (once the new server answers) | Nothing is cleared: the old server is kept in the app's saved servers with its sign-in, so you can switch back without signing in again | The installation ID, and every saved server with its sign-in |
| Remove a saved server | That server's address, sign-in tokens, profile PIN tokens, account identifier, and remembered profile. Removing the server in use also signs it out, as Sign out does | The installation ID and the other saved servers |
| Switch profile | Nothing is cleared; the new profile becomes the remembered one | Other profiles' PIN tokens for this sign-in |
| The server ends your session (for example, it was revoked) | Sign-in tokens and profile PIN tokens | The server address, the installation ID, the account identifier, and the remembered profile, so signing in to the same account reopens it |
| Delete Sent Reports (Settings > Diagnostics) | Asks Silo Diagnostics to delete every report this device sent; the device forgets the ones it confirmed | The diagnostics credential, and any report Silo Diagnostics could not confirm, which the next Delete tries again |
| Remove the app from the Roku | Roku deletes the app's stored data | Nothing on the device. Your server keeps its own records until its operator removes them. Reports already sent to Silo Diagnostics stay until they expire after 30 days, unless deleted first |

On every sign-out, server change, or profile change the app also closes its
screens, so artwork and details loaded for one account or profile are not
shown to the next.

## Unencrypted connections

If your server's address starts with `http://`, the app asks "Connect without
encryption?" before it sends anything. On such a connection your password,
tokens, and viewing reports cross your network unencrypted. Use an `https://`
address with a publicly trusted certificate where you can. The app never
switches an `https://` address to `http://` by itself.

## Children

Profiles, including child profiles and their restrictions, are set up on your
Silo server. The app does not knowingly collect information from children
beyond what any profile's viewing sends to your own server. When a Roku link
opens a title, the app never picks a child profile on its own.

## Changes and contact

We will post changes to this policy at [the policy URL] and change the
effective date. Questions: [support email], [support URL].

---

## Findings for the project owner (remove before publishing)

Places where the code, the spec, and this policy disagree, or where the
policy depends on something not yet confirmed. Paths are repository-relative.

1. **Registry contents differ from the spec.** Spec section 4 lists "the
   active server, installation ID, last profile, and tokens", and plan
   section 4.3 adds profile tokens. The code also stores the account ID and
   the token's expiry and refresh times (`source/storage/registry.bs`, keys
   `account`, `expires_at`, `refresh_at`; assumption AG-37). The policy
   follows the code; the spec text should be updated.
2. **The installation ID is never reset.** It survives sign-out and server
   changes (`source/auth/coordinator.bs`, `endSession`; generated once in
   `components/tasks/ApiTask.bs`). Manual logins use the same
   `X-Silo-Device-Id` across servers. Each phone pairing has its own
   identifier. Operators of servers in one pairing can match that ID. Spec sections 7.4 and 11 allow this. Decide
   whether a server change should make a new one.
3. **Artwork URLs are not checked.** Spec section 11 says to accept URLs only
   from the configured server and its plans and to reject schemes other than
   HTTP and HTTPS. Posters, backdrops, and logos from catalog responses are
   used as given (`source/catalog/cards.bs`, `source/catalog/detail.bs`);
   only trickplay sheets, avatars, and media pass `api.request.isHttpUrl`.
   No credentials go with them, which the policy relies on, but images can
   load from any host and scheme the server names.
4. **"Progress and route events are the only telemetry" (plan section 9.2)
   is narrower than what is sent.** Start and replan bodies also describe the
   device (model number, maker, Roku OS version, model type, UI and output
   resolution, display HDR support, codec answers; `source/playback/capabilities.bs`,
   `deviceContext`), and failure replans carry a redacted Roku error message
   of up to 512 characters (`components/player/Player.bs`,
   `source/playback/session.bs`). All of it goes only to the configured
   server. The policy lists it; the plan's wording should too.
5. **Cache separation between identities is unverified on hardware.** Spec
   section 11 says images and metadata are dropped on account, profile, or
   server changes. The navigation stack resets and the playback capabilities
   cache is keyed by identity, but Roku's own image cache keeps bitmaps from
   screens already left (hardware run 5, texture row), and plan step M1-4's
   "no previous-account artwork after a server change" has no hardware row.
   The policy's "not shown to the next" claim needs that check.
6. **Credential confinement and downgrades are not fully in the client's
   control.** Roku follows redirects without telling the app, forwards
   `X-Profile-Id` and `X-Profile-Token` (and a login body on a 307) to the
   new origin, and the `Video` node sends all three credential headers to
   absolute cross-origin playlist children (hardware run 1, H1 steps 3–5;
   assumption A-14). A server that redirects `https` to `http` would also be
   followed; H1 step 6 has not run. AGENTS.md says credentials go only to the
   configured origin; today that holds only for servers that never redirect
   authenticated routes and keep playlist children relative (server issue
   S-20, prototype only). The policy therefore promises what the app
   attaches, not where Roku may forward it.
7. **Two platform data flows are not in spec section 11:** Roku's voice
   keyboard, and the launch and dialog beacons to Roku OS. Whether Roku
   uploads beacon timings is unconfirmed: Roku's performance page says only
   that "the Roku OS records key app performance metrics"
   (<https://developer.roku.com/dev/docs/measuring-channel-performance>).
8. **Signed playback URLs and response bodies pass through temporary files**
   (`tmp:/api`, assumption AG-42; `components/tasks/ApiTask.bs`). Login,
   refresh, and PIN bodies stay in memory. Roku documents that `tmp:` is not
   kept after the app exits
   (<https://developer.roku.com/dev/docs/file-system>); the files are local
   only.
9. **Sign-out waits for playback reports.** An identity change waits up to
   10 seconds for the old identity's playback jobs (`source/playback/worker.bs`,
   `deferSession`; spec section 9.5) before tokens are cleared. Spec section
   11 says sign-out clears credentials even when the server is offline; that
   holds, after at most that wait.
10. **No support contact or policy link in the app.** The Roku Distribution
    Agreement, Exhibit A §3.4, says support contacts must be "easily
    discoverable by end users"
    (<https://docs.roku.com/published/developerdistribution/en/us>). Whether
    the store listing satisfies it is unconfirmed. Roku's provider data
    policy requires a privacy policy link before publishing
    (<https://docs.roku.com/published/providerdatapolicy/en/us>).
11. **Registry removal on uninstall** is Roku's documented behaviour ("the
    user uninstalls the application",
    <https://developer.roku.com/dev/docs/roregistry>). The same page says
    apps signed with the same developer ID share one registry, so a beta and
    a public app signed with one key would share stored sign-ins (an
    inference; Roku does not name beta apps there).
12. **Placeholders to fill:** publisher, effective date, policy URL, support
    email and URL, and whether a terms-of-use document exists.
13. **Diagnostics reports go to a service the Silo project runs**
    (`components/tasks/DiagnosticsTask.bs`, collector
    `https://diagnostics.siloserver.org`). Confirm who operates Silo
    Diagnostics and name them here. The collector's own retention (30 days)
    and its Access-protected review inbox are described in the
    silo-diagnostics repository, not here.
14. **What the log rewrite removes is best effort** for free text a server
    sends (error messages, problem titles). The rewrite
    (`source/diagnostics/scrub.bs`) removes everything the collector's
    privacy check looks for, and the collector flags any line that still
    matches; a title or a name in plain words is not something either can
    recognise. The app does not log titles, search terms, or names itself.
15. **The diagnostics log uses `cachefs:`**, which Roku shares among apps
    signed with the same developer key and clears on restart or when it
    needs the space (<https://developer.roku.com/docs/developer-program/getting-started/architecture/file-system.md>).
16. **Confirm the Sync service disclosures.** Check the relay and store
    operators, retention of connection records, inbox deletion and the
    current on-device data lifecycle before publishing this draft.
