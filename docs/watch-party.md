# Watch Party for Roku

**December update.** Section 4 includes the optional upgrades for the
episode picker, lobby and synchronized playback. Earlier device runs
below cover the original behavior. Repeat the mixed client checks in
section 12 for the upgraded protocol.

**Original release.** The room core (section 11: the room task, its rules,
and the routes), AppScene's wiring, the player's part, and the screens
(section 4: the page, lobby, ballot, invitation, options, picker, the
room panel, and the entry points) are tested headless (section 12.2) and
on a Roku Ultra 4850X and a Streaming Stick 3840R (Roku OS 16.0.4),
against a sandbox server with a web client as the other member. Spikes
W0-1 to W0-4 ran (section 12.1; W0-4's peak on the Stick was 98 MB,
about 34% of the app's limit). Every guest and host flow passed
on both devices: joining by code, starts on direct, copy-remux, and
transcode plans, pause, resume, and seek barriers, refusals, the room
panel, a late join and Continue here on a long-GOP direct file, socket
rotations and a 10 s outage, the invitation, options, vote rooms, the
picker, and End. Not run on a device: a late join into a copy-remux or
transcode plan; a Roku holding (section 7.5) as the host; a copy-remux
seek with the Roku as the host; scanning the invitation's QR code with a
phone (it was decoded from a screenshot); parking at the end of the
file as a guest; and the host's "Return everyone to lobby" at the end
of the file, never shown because the server returned the room to the
lobby within 2 s of the end. Section 13 lists what is open.

**Last updated:** 2026-12-14

**Companion to:** [`spec.md`](spec.md) (product and platform rules). This
document says how the Roku app takes part in a Silo Watch Party: a room of
viewers on any Silo client who watch one title in step, with one of them as
host.

**References** (read 2026-10-31):

- silo-server `1e4ca21bf`: `internal/watchtogether/`,
  `internal/apiv2/watch_together_*.go`,
  `internal/api/handlers/watch_together*.go`, `docs/realtime-api.md`,
  `docs/architecture/watch-party-synchronization.md`,
  `docs/architecture/watch-together-rooms.md`. The server calls the
  feature Watch Together; every client calls it Watch Party.
- silo-apple `15f4153e`: tvOS is the UI reference (section 5.1 of
  `spec.md`). `iosApp/iosApp/WatchParty/`, `Screens/WatchParty/`,
  `Screens/Player/WatchPartyPlaybackAdapter.swift`.
- silo-android `77e316ff5`: the seek-only correction path and its tests.
  `shared/src/commonMain/kotlin/org/siloserver/silo/watchtogether/`
  (`RoomCatchup.kt`, `RoomPlaybackBinding.kt`, `RoomClock.kt`).

## 1. Decision summary

| Topic | Decision |
| --- | --- |
| Scope | Full tvOS parity: host and join, host-pick and vote rooms, suggestions, the party picker with Who's Seen It, Rejoin, the invite screen, party options, and the in-player room panel (owner, 2026-10-31; decision D-10) |
| Release | On in every build, gated only by the device and the server (section 3). No bs_const switch and no Settings toggle (owner, 2026-10-31; D-10) |
| Transport | The server's existing room socket (`silo.room.v2`) through Roku OS's native `roWebSocket`. No second server API (owner, 2026-10-31; D-10) |
| Platform floor | Roku OS 16.0, the first with `roWebSocket`. Older devices show no Watch Party. The app tests `CreateObject("roWebSocket")`, never the version number |
| Correction | Seek only. Roku's `Video` node has no playback rate, so the Roku corrects drift as Apple TV and rate-incapable Android players do (section 7.5) |
| Playback | Each member plays its own protocol v3 session of the room's file, started paused and attached to the room (section 8) |
| Joining | By the 8-character code on a code keypad, or Rejoin. A Roku cannot open invitation links (section 4.2) |

## 2. Transport

### 2.1 `roWebSocket`

Roku OS 16.0 adds `roWebSocket` and `roWebSocketEvent`
([developer.roku.com/dev/docs/rowebsocket](https://developer.roku.com/dev/docs/rowebsocket),
[/dev/docs/web-sockets](https://developer.roku.com/dev/docs/web-sockets)).
It is a client only, opens `ws://` and `wss://` URLs, verifies TLS peers and
host names, configures its HTTP handshake through `ifHttpAgent`, and reports
open, close, text, and timer events through a message port. The Roku Ultra
4850X in the test set runs 16.0.4 (build 852); the TCL 55R625 runs 15.3.4
and shows no Watch Party until it updates.

Roku's page does not say whether the app can set `Sec-WebSocket-Protocol`,
whether the object answers the server's ping frames, how large a text
message it accepts, or whether it offers compression. Spike W0-1 (Roku
Ultra, Roku OS 16.0.4) found:

- `SetProtocols("silo.room.v2, silo.ticket.{t}")` sends the header as the
  server requires. `AddHeader` with the same header never reaches the
  server.
- `Open(0)` opens asynchronously and always returns `false`; the socket is
  open only when event type 1 (opened) arrives, and the client then
  requires `GetSelectedProtocol()` to be `silo.room.v2`.
- Event types: 1 opened `{Protocol, TargetIPAddr, EffectiveUrl}`, 2 closed
  `{Code, Reason, Error, ErrorMsg}`, 3 error, 4 message sent (also for the
  automatic pongs), 5 text, 7 ping received (when the ping has a payload),
  8 pong received, 9 timer.
- Automatic pongs work with `SetAutoPingReply` left at its default.
- Socket IDs are reused, and releasing a socket posts its closed event onto
  the shared port. After `Close()` the TCP connection stays open until the
  object is released.
- A text message over 524,288 bytes closes the socket with code 1009.

`source/watchparty/socket.bs` follows these (section 11).

### 2.2 What the server requires of the socket

From `internal/api/handlers/watch_together_socket_v2.go:74-166` and
`ws_shared.go`:

- `GET {origin}/api/v2/watch-together/rooms/{room_id}/ws` with no query
  string. HTTPS servers use `wss://`, plain-HTTP servers `ws://`, on the
  configured origin only.
- `Sec-WebSocket-Protocol: silo.room.v2, silo.ticket.{ticket}`, exactly
  those two, in that order. The server answers with `silo.room.v2`; any
  other answer ends the attempt.
- No `Origin` header (native clients may omit it), no bearer header. The
  ticket is the credential: single use, at most 30 s old, spent even when
  the upgrade fails. It comes from `POST .../rooms/{room_id}/ws-ticket`
  with the account headers and `X-Room-Token`.
- Text frames only. Compression is optional; the Roku does not ask for it,
  so no message arrives fragmented.
- The server pings at connect and every 20 s and closes a socket that has
  not answered with a WebSocket pong for 30 s. A JSON `pong` does not count.
  If `roWebSocket` cannot answer ping frames, Watch Party cannot ship on
  Roku without a server change; W0-1 decides this first.
- The server closes every socket after at most 5 minutes, or sooner at the
  access token's or room proof's expiry, without a close frame or message.
  The client treats that as routine (section 6.4).
- Client messages are at most 64 KiB. A server `suggestions_update` carries
  the whole list and can approach 5 MB at the 200-suggestion cap, over
  `roWebSocket`'s 524,288 bytes. The client handles it (owner's decision):
  a close with code 1009 reconnects at once, without back-off or
  "Reconnecting", and reads the suggestions over HTTP. More than three such
  closes in a minute take the ordinary back-off.

### 2.3 Credentials

The ticket request carries the same headers as every authenticated request
(spec section 7.4), and only to the configured origin. Neither the ticket
nor the room proof is logged, stored in the registry, or put in a URL. A
ticket needs an access-token login session; the borrowed identity of a
SiloControl handoff (`silocontrol.md` section 8.3) is refused, so a handoff
player never joins a party.

## 3. Availability

Watch Party shows, in every build, when all of these hold:

- `CreateObject("roWebSocket")` returns an object;
- `GET /api/v2/watch-together/capabilities` reports `state` `available`,
  `allowed` true, `socket_protocol` `silo.room.v2`, and
  `connection_replaced` true;
- `GET /api/v2/playback/capabilities` lists `watch_party_coordinator_v1`
  and `fixed_media_file_v1`;
- the session is an account sign-in, not a handoff.

Optional capabilities change the UI as on tvOS: `staged_selection` (hosting
needs it; without it a host's pick plays at once), `lobby_ready`,
`selection_mode_switch`, `stop_playback`, `vote_host_override`, `picker`,
`member_state` with `max_member_state_ids`, and the playback feature
`watch_party_source_fallback_v1`. The optional `party_upgrades` capability
enables the room countdown, shared bookmarks, private dismissals, activity
and explicit seek permissions. The client sends the device autoplay
preference on each upgraded socket so the room can stage the next episode
when the device requires a manual start.

The capabilities are read at sign-in, on a server or profile change, when
the Watch Party page opens without a party, and on Check Again. A failed
read keeps the last answer. The capabilities endpoint supports `ETag`.

## 4. User experience

Every screen follows tvOS at `15f4153e` in layout, wording, focus, and
order, measured on the 1920×1080 canvas, except where section 10 lists a
Roku difference. tvOS's metrics: seat 128, seat gap 36, page inset 88,
hero title 88, body 26, caption 20, eyebrow 17 (uppercased, tracking 2.04),
code 30, ballot poster 220×330, pill buttons 76 tall (29 SemiBold primary,
26 secondary), disabled controls at 45% (`WatchPartyComponents.swift:17-40`).

### 4.1 Entry points

- **Avatar menu**: "Watch Party", or "Return to Watch Party" while in a
  party, after History and before the divider (tvOS `TVTopMenuBar.swift`
  1191-1206; the slot `source/home/shell.bs` reserves). It opens the Watch
  Party page.
- **Movie detail More** offers Watch Party to create a room or stage an
  item as host. During playback the host action reads Play for everyone.
  Other viewers see Suggest to Party. The action carries the selected file.
- **Series detail More**: the same item for the episode the action row names
  (spec section 5.6), shown when there is one.
- **Card Options (`*`)**: none. tvOS's episode-rail context item has no Roku
  equivalent (spec section 5.9: Roku's episode rail has no context menu).

From a title (`WatchPartyEntry.open`):

- not in a party: create a host-pick room, then select the title (the
  "Starting your party" hold, section 4.2);
- managing a host-pick room: select it; staged in the lobby, played for
  everyone at once during playback;
- otherwise: add it as a suggestion. tvOS suggests only in the lobby and
  does nothing during playback; the Roku says "You can suggest titles
  from the party's lobby." instead (section 10).

Joining a different party while in one is refused with "You're already in a
party. Leave it to join a different one."

### 4.2 Watch Party page, not in a party

Left column (760 wide): eyebrow "WATCH PARTY", "Watch something\ntogether"
(88 Bold), "Pick a title, share the code, and everyone's playback stays in
step.", and the status banner. Right column (640 wide):

- HOST: "Start a party" (primary), "Start a party and let everyone vote",
  and the Rejoin row (section 4.3);
- JOIN: "Join with a code" opens the code keypad (section 10); "Check
  again" shows while the server's support is unknown or refused.

Initial focus is Rejoin when there is a recent party, else Start a party.
Back leaves the page and never leaves a party. Banners: the last error in
the warning tone, else "Checking Watch Party support…" or "Watch Party is
not available for this profile on this server." in the neutral tone.

Creating sends `POST /rooms` with a fresh UUID `room_id`, reused if the
outcome was uncertain. While a party starts from a title, the page holds
the title's backdrop with a centred spinner that owns focus ("Starting your
party"), so Back can leave a slow request.

### 4.3 Recent party and Rejoin

The registry keeps one recent party per server, account, and profile: its
room ID, code, and selected title, with the time it was written. Never a
token or proof. It lasts 24 hours, is renewed at most hourly while a party
runs, and is deleted when the party ends, a rejoin is refused for good,
the viewer signs out, or the server is removed.

The Rejoin button reads "Rejoin {title}", "Rejoin recent party" without a
title, or "Continue here" after another device took the profile over, with
"Rejoining here disconnects this profile's other device from the party."
under it. Rejoin sends `POST /join {code}` and requires the stored room ID
back.

### 4.4 Lobby

- **Top row:** "Watch Party" with the connection dot ("Host away",
  "Open", "{n} here", "Connecting", "Reconnecting", "Disconnected"); on
  the right the code pill ("JOIN WITH", the code, a QR glyph), which opens
  the invite screen, and the Options circle button.
- **Hero:** eyebrow, title, and caption as tvOS's table
  (`WatchPartyHubView.swift:558-603`): "UP NEXT · TOGETHER" or "NOW
  WATCHING · TOGETHER" with the title, a facts line (subtitle, year,
  runtime, quality chips "4K"/"1080p"/"720p"/"HDR"), a three-line overview,
  and "You chose this" or "{Host} chose this"; "A title you can't see" or
  "Loading title…" before the item reads; "YOUR PARTY IS OPEN" with "Pick
  something\nto watch" (manager) or "Waiting for\n{Host}" (guest) and their
  captions; in a vote lobby "VOTING · {n} TITLE(S)", "What are we
  watching?" at 60, and "Everyone votes. You start the leader." or "Tap a
  title to vote. {Host} starts the winner.". `{Host}` falls back to "The
  host". Spoiler rules hide an unwatched episode's still and overview
  (spec section 5.6), and a hidden still uses the Roku's small-decode blur.
- **Backdrop:** the item's backdrop, else its poster dimmed, else (vote)
  the leading suggestion's poster, under tvOS's two gradients.
- **Status banner**, first match: the last error; "This title isn't
  available to your profile. Choose something else so everyone can watch."
  (manager) or "…{Host} will need to pick something else." (guest);
  "{Host} lost connection. The party holds for two minutes while they come
  back."; "Reconnecting to the party…".
- **Seats** ("HERE NOW" with "nobody connected", "only you so far", "{r}
  of {n} ready", or "{w} of {n} watching"): host first, then you, then by
  name. A seat is a gradient disc (palette pair by djb2 of
  `"{user_id}:{profile_id}"` mod 6) with the name's first letter, a ring
  for its state, a check for ready or watching, the name, and "Host",
  "You", and a state ("not ready", "reconnecting", "buffering",
  "syncing", "joining"). Seats are not focusable; the dashed "Invite" seat
  after them is, and opens the invite screen. Vote lobbies draw seats at 80.
- **Buttons** (bottom right, secondary then primary, initial focus on the
  primary), from `WatchPartyLobbyState.swift:274-296`:
  - playing: "Return to playback"; in the room panel after the end of the
    file, "Return everyone to lobby" for a manager with `stop_playback`,
    else none; a guest who cannot see the title gets none;
  - lobby, manager, vote: "Start {winner}" when there is one, else
    "Suggest a title"; secondary "Suggest";
  - lobby, manager, host pick: "Choose a title", "Start for everyone" once
    staged (disabled while a pick is unconfirmed), or "Change title";
    secondary "Change title" beside Start. With a shared bookmark the
    focused action becomes Resume at the displayed time. Left reaches
    Start from beginning and Change title. Play uses the focused default.
  - lobby, guest with `lobby_ready`: "I'm ready" / "You're ready" (with
    "tap to undo"), sending `lobby_ready`; vote rooms add "Suggest a title";
  - playing, manager, host pick: secondary "Choose something else".
  Start is enabled only while connected. Play/Pause on the remote presses
  Start when Start is the primary and enabled.
- **Hints** under the buttons (lobby only): "Suggest a title to get the vote
  going.", "Nobody has voted yet.", "Everyone's ready.", "{A}[ and {B}][ and
  others] hasn't/haven't marked ready. You can still start.", "{Host}
  starts {winner|the winner} when voting settles.", "{Host} starts the
  movie when everyone's set.".

The winner is the highest `vote_count` above zero, ties to the earliest
`created_at`, then the lowest ID. A vote room's Start promotes it (`POST
/suggestions/promote`).

### 4.5 Ballot (vote lobby)

A row of candidate cards (220×330 posters) in server order, then the
"Suggest a title" / "Anyone can add one" card. A card shows its votes
("{n} VOTE(S)", inverted on the leader), a check when you voted, a leader
outline, the title, and the note in quotes or the subtitle. OK toggles your
vote (`POST`/`DELETE .../vote`); it waits while your own vote is unknown or
the socket is down. Options (`*`) offers "Start this one" to a manager
(with `vote_host_override`) and "Remove suggestion" to a manager or the
suggester (same user and profile).

Your own votes come only from `GET /suggestions`; `suggestions_update`
says `voted_by_me` false for every row, so the client keeps its rows'
votes from the last read and reads again after the frame. The list is read
after each connect, as the server sends none then. Errors: "Your change was
saved, but the suggestions could not be refreshed. {error}" and "Could not
refresh suggestions. {error}".

### 4.6 Suggestions in a host-pick lobby

When a host-pick lobby has suggestions, a strip to the right of the hero:
"SUGGESTIONS · {n}" and "Queue one to put it up next." (manager) or "The
host decides what plays." (guest), with 120×180 posters. OK on a card
stages it (or plays it without `staged_selection`); Options offers "Remove
suggestion" under the ballot's rule. Only cards that can be queued or
removed take focus.

### 4.7 Invite screen

Full screen over the selected item's backdrop. Left: "INVITE FRIENDS",
"Join with this code" (70.4 Bold), "Anyone with a profile on this Silo
server can enter it from Watch Party.", the code (72, tabular), "Or scan to
open the invitation on a phone.", and "Done", which has focus. Right: a
560 px QR code of `invite_path` resolved against the configured origin,
drawn by the app's `QrCode` view (`QrTask`). Without an invite path (a
guest) there is no QR and no scan line. Back closes it.

### 4.8 Picker

"Choose a title" (select) or "Suggest a title" (suggest), full screen, with
Search and Close in its top strip. Shelves, empty ones left out, movies,
series, and episodes only:

1. Continue Together uses `shared_history` from `GET /rooms/{id}/picker`.
   A shared card names the movie or episode and its shared position. A
   completed episode can advance the card to its successor. Only when
   the array is absent does the app use the older `continue_together`.
2. Continue Watching uses this profile's personal Home resume and Next Up
   cards. The party receives only items the user chooses to share. Cards
   matching a shared pick and its position appear once.
3. "On Your Watchlists": `watchlist_union`, or without `picker`
   `GET /api/v2/catalog?type=video&limit=40&source=watchlist`;
4. up to four Home discovery rows from `GET /api/v2/home/sections`,
   leaving out tvOS's excluded types (recently added and released, new to
   library, continue watching, next up, next in series, watchlist,
   favorites, activity, because you watched, recommended for you, similar
   users, taste match, forgotten favorites);
5. "Recently Added Movies" and "Recently Added Series":
   `GET /api/v2/catalog?type={movie|series}&limit=24&sort=-added_at`.

Empty: "Nothing to pick from yet" / "Search for a title, or add something
to a watchlist.", focus on Search. Search uses the app's Search page
keyboard and grid ("Search movies and series…", "No results" / "Try a
different search term"), without audiobooks.

In upgraded rooms Options (*) on a shared or personal card focuses Hide
for me in the top strip. OK requests the dismissal for the current
profile. When the server confirms it, focus stays on Undo, including
when the last card disappears. A failed change shows a notice and keeps
the previous action available for retry. Home history and other profiles
keep their own state.

When a host is choosing a title in a lobby with staged selection and
`party_upgrades`, a series opens on the group's episode or the catalog's
suggested episode. Select on an episode stages it immediately. The rail
shows Who's Seen It for its focused card, reading one page at a time up
to `max_member_state_ids`. If staging fails, confirmation uses the same
request so Back restores the history for the whole page. Suggestions,
movies and changes during playback still open the confirm page. On older
servers an episode or a group `next_up` opens that page too. Other series
open the episode browser
("WATCH PARTY · CHOOSE AN EPISODE" or "…
SUGGEST AN EPISODE", the series title, season tabs, the episode rail, the
focused episode's line and overview under spoiler rules, "No episodes in
this season" with "Reload episodes").

Confirm page: backdrop, 260-wide poster, "WATCH TOGETHER" or "SUGGEST TO
THE PARTY", the title (79.2 Bold), facts, a six-line overview, and the
button with focus: "Add suggestion" (`POST /suggestions`), "Choose for the
party" (`PUT /staged-selection`, lobby with `staged_selection`), or "Play
for everyone" (`PUT /selection`). "See all episodes" opens the browser
when the choice belongs to a series. Success closes the picker.

**Who's Seen It** requires `member_state`. For a title outside the current
episode page, confirmation sends `POST /rooms/{id}/member-state
{content_ids:[id]}`. The page shows "Checking viewing history…" and then
one row per connected member with "Watched", "In progress", "Not watched"
or "No viewing history". It adds " · Watchlist" for members who saved it.
If the read fails, the page shows "Could not load member watch history.
{error}".

### 4.9 Party options and ending

Options opens "Party options" (a 900-wide card over a 62% scrim; focus on
Close; Back closes it). A manager sees "Who chooses" ("Everyone votes" /
"Host chooses"; lobby with `selection_mode_switch`), "Playback controls"
("Host only" or "Everyone"), "Play next episode automatically" for
rooms where the host chooses, "Return everyone to lobby"
(playing with `stop_playback`), and "End party for everyone". Everyone sees
"Leave party" and "Close".

Everyone grants play, pause, seek and manual marker skips. A saved
"Guests can play and pause" setting stays limited until the host chooses
Everyone explicitly. Older servers retain the existing toggle. Autoplay
is on by default for upgraded host rooms and is independent of solo
playback preferences.

End party asks "End this party for everyone?" (Cancel, End Party) through
the app's `ConfirmDialog` and sends `DELETE /rooms/{id}`. Leave party closes the socket and
forgets the room; the server learns from the socket. A host who leaves
keeps the room open for two minutes.

### 4.10 In the player

- **Start:** the room opens the player when it plays, and closes it when
  the room returns to the lobby or ends. It starts paused and moves only
  on room commands.
- **Back:** every step of the player's Back ladder (spec section 5.7) that
  would close the player opens the room panel instead: the lobby over the
  player, which stays mounted beneath, with "Return to playback" as the
  primary. Back in the panel (with nothing open over its lobby) and
  "Return to playback" close it and give focus back to the player; the
  player takes no focus while it is open. The error screen's Go Back opens
  the panel too. Options and the subtitle search close as the panel
  opens (voice's stop opens it with them open). The panel closes by itself when the party goes (a leave,
  an end, a replacement) or the room returns to the lobby, and the player
  closes with it.
- **Status pill** (top right, after 500 ms): "Reconnecting to the party…",
  or "Syncing with the party…" while the room waits, the player buffers or
  seeks for the room (until the seek's real landing shows, and through a
  barrier's muted roll, section 7.4), or this member is syncing. It
  replaces the buffering-quality pill, which a party never shows.
- **Activity** shows one small card in the upper left for 2.5 seconds,
  naming who joined, left, paused, resumed, jumped to a time or skipped a
  segment. New actions replace older cards. Focus stays where it was.
- **Off in a party:** solo Up Next, solo autoplay, On Deck, and next-episode
  controls; auto-skip of intros, recaps, and credits; the buffering-quality
  pill and every quality step-down; network-change replans; the version
  menu; Shuffle; voice commands other than play and pause, which follow the
  permissions below.
- **Permissions:** play and pause follow `self_can_control_transport`;
  seeking (scrubbing, skip, Replay, chapters, voice seeks, Skip Intro and
  the other skip buttons) follows `self_can_seek`. Without that field only
  the host can seek. Allowed actions become
  `transport_request`; a seek holds the scrubber on its target until the
  room's command runs. A refused press shows "Only the host can seek." or
  "Only the host can play or pause." for 3 s (section 10).
- **Next episode.** At the end of an episode the server can send a new
  selection with a ten second countdown. Every member sees the episode,
  time and ready count as playback prepares under the cover. Only the host
  sees Play now, Cancel and Change title. Change title opens the picker
  when the matching cancellation returns to the lobby. Back cancels for
  the host and opens the panel for a guest. A countdown at zero says Preparing until the server acts.
  A manual start or a room with an older player can return to the lobby
  with the next episode staged.
- **End of file:** the player pauses until the room acts. The
  manager's panel offers "Return everyone to lobby" (with `stop_playback`)
  in place of "Return to playback", and a guest's offers neither. The room
  returning to the lobby closes the panel and the player, and the Watch
  Party page's lobby shows: the page beneath the player, else a new one in
  the player's place. A load that ends early reloads where it stopped;
  loads that keep ending at one position park there after two reloads,
  and one that opens within 5 s of the end is the end.
- **Tracks:** audio, subtitles, and quality stay each member's own choice.
- **Errors:** "The Watch Party's selected media version is unavailable."
  when the plan names another file; source fallback as section 8.3.

### 4.11 When a party ends for this device

| Trigger | Message | Rejoin |
| --- | --- | --- |
| `room_closed`, phase `ended`, `409` on a read or ticket, or End party | "This party has ended." | No; the recent party is deleted |
| `connection_replaced` | "This profile joined the party on another device. Rejoin here to take over playback." | "Continue here" |
| `401`/`403`/`404`/`410` on a read or ticket, or a wrong protocol | "The party connection expired or is no longer available. Join again to continue." | Yes |

The player and panel close, and the Watch Party page shows the message
(section 10). The page takes the place of whatever player is on top,
the party's or another title's (one opened before this device joined;
playing another title in a party leaves it, section 9), which stops, so
no video plays on beneath it; a Watch Party page just beneath that
player goes with it, so two never stack. A sign-out, profile switch, or
server switch leaves the party silently. Local Play asks first (section 9).

## 5. Server contract

All routes are under `/api/v2/watch-together`, with the account headers.
Room routes for members add `X-Room-Token`, the room proof (a 24-hour JWT)
that every snapshot response renews; host routes check the host's account
and profile instead. Errors are `application/problem+json`.

| Route | Who | Notes |
| --- | --- | --- |
| `GET /capabilities` | any | `ETag` |
| `POST /rooms {room_id, selection_mode}` | any | `201`; replay-safe with the same UUID |
| `POST /join {code}` | any | `404` unknown, `409` closed; membership starts on the socket |
| `GET /rooms/{id}` | member | `403` bad proof, `404`, `409` closed |
| `DELETE /rooms/{id}` | host | `204` |
| `PATCH /rooms/{id}/policy {guest_control_policy}` | host | Read the policy back from the response |
| `PUT /rooms/{id}/staged-selection {content_id, file_id?, library_id?}` | host | Lobby only |
| `PUT /rooms/{id}/selection {...}` | host | Plays at once; never retried |
| `POST /rooms/{id}/playback/start` | host | Never retried |
| `POST /rooms/{id}/playback/stop` | host | To the lobby, item kept |
| `PATCH /rooms/{id}/selection-mode {selection_mode}` | host | Lobby only; clears the stage and readiness |
| `GET /rooms/{id}/suggestions?limit=100&cursor=` | member | Creation order |
| `POST /rooms/{id}/suggestions {suggestion_id, content_id, content_type, title, subtitle?, poster_url?, note?}` | member | `content_type` `movie` or `episode`; 200 per room |
| `DELETE /rooms/{id}/suggestions/{sid}` | host or suggester | |
| `POST`/`DELETE /rooms/{id}/suggestions/{sid}/vote` | member | Approval voting: one vote per suggestion, several suggestions |
| `POST /rooms/{id}/suggestions/promote {suggestion_id}` | host | Any suggestion; never retried |
| `POST /rooms/{id}/member-state {content_ids}` | member | 1 to `max_member_state_ids` |
| `GET /rooms/{id}/picker` | member | |
| `POST /rooms/{id}/source-fallback {selection_revision, failed_file_id, reason}` | connected member | |
| `POST /rooms/{id}/ws-ticket` | member | `{ticket, expires_in, max_connection_seconds, protocol}` |

Start, selection, and promote are not idempotent: the API client must not
replay them after a `401` refresh or a timeout (spec section 6.4).

**Socket messages.** Client to server: `attach_session {session_id}`,
`state_report {session_id, position_seconds, is_paused, command_id?,
is_ready?}`, `ready {session_id, command_id?, position_seconds,
is_paused}`, `buffering {session_id, position_seconds, is_paused}`,
`transport_request {action, position_seconds?, is_paused, intent?}`,
`lobby_ready {ready}`, `ping {client_sent_at}`. Server to client:
`snapshot {room}`, `transport_command {command}`, `pong {client_sent_at,
server_received_at, server_sent_at}`, `suggestions_update {suggestions}`,
`room_closed {reason}`, `connection_replaced {reason}`, and `error {code,
message}`, after which the socket stays open.

With `party_upgrades`, send `party_features {preparation}` at each open.
`party_options` carries `auto_advance` or both `guest_control_policy` and
`guests_can_seek`. A shared bookmark uses `party_start {resume:true}`.
`advance_action {transition_id,action}` accepts `play_now` and `cancel`.
`hide_together` and `hide_personal` carry `content_id`, `hidden` and a
unique `request_id`. The picker waits for a `party_result` matching the
action and request ID. After 2.5 seconds without a receipt, it checks
`shared_history` or `hidden_personal` on a fresh picker read, waiting for
reconnection if needed. It never resends the change by itself. Seek requests
can add `intent` of `skip_intro` or `skip_recap`. A `room_activity` frame
provides `event_id`, `actor_name`, `action` and optional `position_seconds`.
The client ignores duplicates and preparatory events.

Upgraded snapshots can include `self_can_seek`, `guests_can_seek`,
`auto_advance`, `resume_position_seconds` and `up_next`. A pending room
has phase `playing` with playback state `waiting`. The `up_next` object
names the transition, `starts_at`, `ready_count` and `participant_count`.
On reconnect, the room GET and socket greeting can show a lobby with
`preparation_pending: true` until the server reads `party_features`.
A device that supports preparation keeps the current player through
these responses. A confirmed lobby ends playback.

**Snapshots.** A snapshot older by `generation` than the one held is
dropped; an equal one from the socket wins. `selection_revision` changes
only on start, select, promote, stop, item end, and source fallback, and a
new value means a new playback session. On the socket `user_id`,
`selected_file_id`, and `selected_library_id` are numbers; over HTTP they
are strings. The client stores them as strings. `anchor_position_seconds`
is already projected to when the snapshot was built, and
`anchor_updated_at` has whole-second precision, so the client never syncs
from a snapshot (section 7.2).

## 6. Room connection

### 6.1 Order

Join or create, then: read the room, request a ticket, open the socket. On
open, start the clock (section 7.1), read the suggestions, and attach the
playback session when there is one.

### 6.2 Snapshots and the room's state

The client keeps the newest snapshot and derives the page and the player
from it: phase `lobby` shows the lobby (a set `selected_content_id` is the
staged item), `playing` opens the player for `selected_file_id`, `ended`
ends the party (section 4.11). Membership flags (`is_ready`,
`is_buffering`, `is_syncing`, `lobby_ready`, `connected`) drive the seats.

### 6.3 Errors on the socket

`bad_request` before the attach is confirmed goes to the banner; after it,
to the log only. The attach is confirmed once a snapshot the socket
received after its first names the session (section 7.3), not by the held
snapshot: the server keeps a member's session across sockets, so after a
reconnect the held snapshot and the new socket's first one both name it
before the server has answered the new attach. `internal_error` goes to
the banner. A message the client does not know is ignored.

### 6.4 Reconnect

- A socket that was open for 30 s or more reconnects at once and shows no
  "Reconnecting": that is the server's 5-minute rotation.
- Otherwise the client waits 0.5, 1, 2, then 5 s with up to 25% jitter
  between attempts, showing "Reconnecting", and gives up after 6 failures
  and 150 s without a healthy socket, as Android does.
- `409` on the read or ticket ends the party; `401`/`403`/`404`/`410`, a
  wrong protocol, or `connection_replaced` stop reconnecting
  (section 4.11). A `401` first refreshes the access token through the
  single-flight coordinator (spec section 6.4), once.
- A socket whose open has not answered, opened or closed, within 15 s
  is closed and counts as one that failed.
- A pending command is dropped when its socket closes. After a reconnect
  the client attaches again; the server answers with a sync command.

## 7. Synchronization

The server keeps the room's position and sends timed commands; each member
decides how to meet them. These rules are the ones Web, Apple, and Android
share (`watch-party-synchronization.md`), with the seek-only path.

### 7.1 Clock

`ping` on connect, every 2 s until 4 samples, then every 15 s. For each
`pong`: round trip = (receive − send) − (server sent − server received);
offset = ((server received − send) + (server sent − receive)) / 2. Keep
the last 8 samples under 5 s round trip and use the offset of the fastest.
When a new sample's offset differs from the best by more than
(rtt₁ + rtt₂) / 2 + 50 ms, the clock stepped: drop the samples.
Timestamps are RFC 3339 with up to nine fractional digits, parsed by hand
to milliseconds; local time comes from a monotonic `roTimespan` anchored to
`roDateTime` at start. Without a clock the client waits paused, and after
3 s says "Waiting for party timing. If this continues, leave and rejoin."
(section 10).

### 7.2 The room's position

The reference is the last command this member executed, never a snapshot:
`room = position_seconds + (server_now − execute_at)` while playing, or
`position_seconds` while paused. A command runs at its `execute_at`
converted to local time, at once if that has passed (a late Play is
projected forward), and play state and seeks change only when it runs,
never when it arrives. Positions are source positions
(`source/playback/seek.bs`).

### 7.3 Reports

- `attach_session` as soon as the playback session is committed, again
  every 1.5 s until a snapshot sent after it names it in
  `attached_session_id`, and after every reconnect. Each socket's first
  snapshot answers nothing: the server sends it before it reads the
  socket. Until the attach is confirmed, nothing below is sent.
- `state_report` every 1.5 s with the last executed `command_id`, only when
  the player has a real position: none while stalled, seeking, loading,
  or within 250 ms of a pending command. After a command, reports wait
  until the player shows that command's play state (at least 250 ms, at
  most 3 s).
- `ready` (and `state_report {is_ready: true, command_id}`) every 500 ms
  while the room waits on a seek this member must acknowledge, until a
  snapshot after the command shows this member ready (readiness moves no
  `generation`, so any later snapshot counts), or while this member
  catches up (`self_ignore_wait`, or its own buffering), and only while
  the player is playable: never while it seeks, loads, or stalls, which
  would tell the room it recovered. Both wait for a sample that shows the
  player ran the last command's `playerCommand` (its `commandSeq`): the
  task decides on the last sample, so one from before the command, even
  near a seek's target, would acknowledge where the member was. Never
  otherwise: a `ready` in a playing room causes another sync seek.
- `buffering` once per stall, after 2 s without progress while the room
  plays. The 2 s restarts after each seek and command.

### 7.4 Seek barrier

A room seek sets the room waiting. The member seeks exactly to the
target and acknowledges. The server accepts a guest within 1 s of the
target (5 s for a stalled guest's own seek naming the command), a host
within 15 s, and after 10 s, once any member is ready, continues without
the rest, who catch up alone.

**Landing on Roku (W0-2).** On a direct-play plan `Video.seek` lands on
the keyframe at or before the target: 0.17 to 1.56 s short with a
2.002 s GOP, playing again 209 to 721 ms after the seek. Right after it
resumes, the Video node first reports the requested position, then the
real keyframe position. So the player reports itself seeking until the
node shows a position other than the target (at most two such echoes;
then, or once the settled node has reported nothing new for 1.2 s, the
last report is the landing), and nothing reads the echo as a landing:
not the acknowledgement, not section 7.5's residual, not the late
joiner's realigning seek (`source/watchparty/landing.bs`).

**Rolling to the target.** A barrier's command carries the window the
member may land short by and still acknowledge where it is: the
server's own, 1 s for a guest and 15 s for the host
(`watchparty.sync.settleTolerance`). The player mutes, lets the node play
after Roku's resume while it measures, and then:

- landed within the window: pauses there and acknowledges as it is;
- landed further past the target, on a plan that seeks in place, with
  3 s left: seeks to the target once more, still muted, and goes on from
  where that lands. On the Ultra a guest a little past the target (a host
  seek near where everyone is) sometimes landed on the keyframe after it,
  1.3 to 4.2 s past on FX-007, where the server never accepts its ready
  and the room waited out its 10 s; from there the same seek lands at or
  before the target. A second landing past it acknowledges as it is;
- landed shorter, on a plan that seeks in place, with time left: plays on
  muted to the target, pauses there (0.1 s early, for the pause's own
  delay), then acknowledges;
- a copy-remux plan that does not seek in place (every seek outside its
  window a `seek_reanchor`: a growing playlist, or a complete one whose
  window leaves part of the source out, from a resume point or with a
  playlist that ends early), the end of the file, or too little time
  left: acknowledges as it lands. A copy remux whose timeline seeks
  anywhere (a complete playlist from 0 to the source's end) seeks in
  place and settles as a transcode does.

The settle ends within 7 s of the seek, so the acknowledgement beats the
server's 10 s wait; a paused node that reports nothing plays muted once
to show where it is. The sound comes back as the settle ends, on the
room's next command, on a failure or the end of the file, and when the
player closes; a phone's mute meanwhile is the viewer's, and stands.

### 7.5 Correction without a rate

Drift = player position − room position, checked every 500 ms after 1 s
of settle from the last command or seek. Constants from
`RoomCatchup.kt:36-80` and `WatchPartyPlaybackAdapter.swift:62-205`:

| Situation | Action |
| --- | --- |
| Playing, drift ≤ 1 s | Nothing (the server's band is 1 s) |
| Playing, drift > 1 s and ≤ 5 s (2 s for the host executing a command) | Seek in place to room + lead. Lead starts at 0; after each correction seek settles, lead = clamp(lead + residual, 0, 2 s). A residual over 1 s doubles the wait before the next seek, 1 s up to 16 s; a hit resets it to 1 s. Once this plan's landings fall short by more than 1 s: overshoot, then hold (below) |
| Playing, drift > 5 s, or an in-place seek is a reload on this plan | Budgeted reload aimed ahead (below); on an in-place plan whose landings fall short by more than 1 s, and within 15 s, overshoot, then hold instead; on a copy remux without unrestricted seeking, a held reload aimed ahead of the room (below): a drift over 1 s, which a held reload lands within the deadband, reloads, no faster than the budget |
| Command while paused or stopped | Seek first only if drift > 5 s, or > 1 s when an in-place seek is possible. Joining a playing room from behind on an in-place plan: overshoot, then hold (below). Otherwise (a remux with limited seeking, or a member ahead of the room), seek once more aimed ahead by the first seek's duration if it left more than 0.4 s |
| Room `seek` command | Exactly to the target, no lead |

**In place on Roku.** Roku reports no buffered range (spec section 9.6).
Direct play, transcodes and copy remuxes with `can_seek_anywhere` use
`Video.seek` for corrections in place. A growing playlist or a complete
playlist with a limited window uses the reload budget for corrections.
The player can reload locally within that window and asks for
`seek_reanchor` outside it (spec section 5.7).

W0-2 confirmed the direct-play case (the
seek lands up to one GOP short, section 7.4); transcode plans are not
measured yet. A correction seek's residual is read after its real landing,
never from the target the node echoes first (section 7.4), so the lead
learns the keyframe shortfall as well as the seek's time.

**Overshoot, then hold** (owner's decision, 2026-11-01). A direct-play
file's keyframes may sit far apart: FX-007's are 0.9 to 12.5 s apart
(ffprobe; 5.9 s on average), so a seek lands up to 12 s short, far past what a 2 s lead can absorb, and
a late joiner stayed 1 to 8 s behind for over two minutes while the
server corrected it every 10 s (bug 5 of the Streaming Stick's
end-to-end run). A Roku member cannot play faster to close that, so it
seeks past the room and waits, paused, for the room to reach it:

- **When.** On an in-place plan: a member at rest behind a playing
  room; a member joining one (Continue here, a rejoin), whose first
  command finds it at rest no more than 1 s ahead, even when it seems on
  the room, since its load's own start lands on a keyframe short of the
  anchor it asked for (the Stick played 1.5 to 5 s behind before its
  first correction); and any correction on an in-place plan once the plan's recent
  landings fall short by more than 1 s (`PAUSED_SEEK_SECONDS`, the drift
  at which an in-place seek starts), including a correction that would
  otherwise be a reload, since a reload of an in-place plan lands on the
  same keyframes. A room `seek` (the barrier, section 7.4) and a remux
  with limited seeking keep their own rules.
- **How far ahead.** No one knows where the next keyframe is, so the
  member learns how short its seeks land: shortfall = where a seek aimed
  − where it really landed (section 7.4's landing, never the echo), at
  least 0, from every in-place seek it makes (barriers, corrections, and
  holds). The estimate is the largest of the last 4, or 2 s (W0-2's GOP)
  before any landing. A hold seeks to room + 1 s (the room plays on while
  the seek resumes: 0.2 to 0.9 s on the Stick's direct plans) + the
  estimate + 0.5 s, at most room + 15 s, and never within 1 s of the end
  of the file (there it falls back to the rule above).
- **Hold.** The player mutes, lets the node play after Roku's resume
  while it measures where the seek landed (as for a barrier, section
  7.4), and pauses at once on the landing report. Its sample says
  seeking all along (and `holding` once paused), so no `state_report`,
  `ready`, or `buffering` goes out: a paused report while the room plays
  would trigger the server's pause-mismatch correction at once. The task
  then plays it, sound restored, when the room position reaches the
  paused position, less 100 ms for the resume (`HOLD_PLAY_LEAD_MS`),
  timed on the task like a command. A hold lasts at most about 15 s,
  since the aim is that far ahead at most; a landing on the keyframe
  past the aim (below) can add up to a gap, and the player's own 20 s
  limit bounds that.
- **Past the aim.** A seek that lands more than 0.25 s past its aim
  landed on the keyframe after it (on the Streaming Stick, FX-007 now
  and then): the hold seeks once more, to 0.1 s past that keyframe, so
  the node lands on it the usual way, and holds there. A node paused on
  a forward landing reported no position for over 1.5 s once played,
  three times of three, and the member fell behind; no other hold did.
- **Behind anyway.** A landing more than 0.4 s behind the room (the
  deadband) teaches the estimate and seeks again, at most 3 seeks a hold,
  aimed as above but at least past the last aim by the gap it landed
  short by: the keyframe it landed on is the last at or before that aim,
  so the next lies past it (on FX-007 two plain retries landed on the same
  keyframe, each aim just short of the next);
  after that, or for a landing within 0.4 s behind, it plays at once and
  the rules above take over. A landing up to 1 s behind would sit inside
  both the server's band and the corrections' threshold, so nothing would
  correct it once it played (the Stick stayed 1.0 to 1.5 s behind after
  one). A hold seek that never shows a landing within 10 s plays.
- **Ends.** A new room command ends the hold (its play state applies, so
  a play resumes), except a play whose room position is within 1 s of the
  one the hold follows: that is the server's correction for reports sent
  before the hold, so the hold goes on and plays naming it (on the
  Streaming Stick such a correction arrived mid-hold, found the member
  ahead, and undid the hold). An error and the end of the file (sound
  restored; after an error the member wants to play again), the player
  closing (Back's panel does not close it, so the hold goes on beneath
  the panel), and a deep link or another title (which close the player)
  end it too.
  If the task never plays it, the player ends the hold itself 20 s after
  it paused, and plays.
- **Host.** The host holds too. On the v2 room socket the server takes a
  host's report as the room's decision only beyond 10 s
  (`hostAuthorityDriftSeconds`; the 2 s band is the legacy v1 socket's),
  inside it corrects the host like a guest, and does nothing on a
  report-free stretch outside a barrier (it tracks no report times; only
  a waiting room's 10 s deadline counts readiness). A holding host sends
  nothing until it plays on the room position, so it can neither pull
  the room to its frozen frame nor be paused by a mismatch.

**A copy remux's reload, aimed ahead, then held** (owner's decision,
2026-11-01). This is for a copy remux whose timeline does not seek
anywhere: a growing playlist, or a complete one whose window leaves part
of the source out (from a resume point, or from 0 with a playlist that
ends early), whose corrections outside its window would be reanchors.
One the server serves a complete playlist from 0 to the source's end for
(`can_seek_anywhere`, spec section 5.7) seeks in place and corrects as a
transcode does. On a growing copy
remux every correction is a reload, a
`seek_reanchor` that rebuilds the stream. With the lead-in reanchor (spec
section 9.6) the Ultra on production, a 69 Mbps 4K Dolby Vision remux
served through a proxy whose playlist the server grows slowly, opened
every reload at the stream's origin, 10.3 to 10.6 s short of its
`PlayStart`; the seek forward fell 4.4 to 6.9 s short of it, so the member
stayed 4 to 6 s behind, the server corrected it, and it reloaded again
every 20 to 30 s, each a visible stop. On the sandbox's small fixtures the
same lead-in opened at the target. Roku opens a fresh remux playlist at
its origin or later (the Streaming Stick: up to 8 s past it), never
before it, so a party's correction reload on a copy remux
(`watchparty.catchup`'s `remux*`, `watchparty.sync.beginRemuxHold`):

- **Aims ahead.** It asks for its stream at the room's position when the
  command runs, plus the time a reload takes from its command to showing
  where it opened (6 s before one is measured: on production about 4.5 s
  from the content's assignment to its first frame, after the replan and
  the stop), plus 1.5 s, plus how far below its aim a recent reload
  opened (the server's origin is the keyframe at or before the position
  asked for: 0.2 to 1.0 s on production), at most 17 s ahead. The start
  is the longest of the last 3 reloads' (at most 15 s); an opening past
  the aim teaches nothing, since Roku does not repeat it reliably. It
  asks for no lead-in and waits no 1.5 s, and its load plays from
  wherever Roku opens it: neither the seek to the start nor "reanchoring
  there" runs on it (`partyOpens` in `playback.session`). Where the aim
  would reach into the last second of the file, the reload runs as
  before.
- **Holds.** The playerCommand is `{reload: true, hold: true, playing:
  false}`: the player pauses the content it replaces, mutes, and opens the
  new load paused at its first frame. Only that load's reports count as
  the landing, never the old content's, whose own failure meanwhile (its
  segments answered 410 once the replan moved the stream, on production)
  does not end the hold. It holds paused where it opened, reporting
  nothing, as an in-place hold does, and the Task plays it as the room
  reaches it, less 100 ms. The server's corrections of the same timeline
  during the reload continue the hold, as above. The player gives the new
  load 25 s to show where it opened, then plays, and so does the Task;
  the player's 20 s hold limit stands.
- **Learns.** The Task's first sample of the landing records the reload's
  time from its command and where it opened less where it aimed, for the
  next aim.
- **Behind anyway.** A landing more than 0.4 s behind the room plays at
  once, since another reload costs a whole start; the budget below paces
  the next, aimed by the slower start just learned.
- **Budget.** The reload counts as one of the budget's (below), and its
  hold's end (its play, the player's own end, or the 25 s limit) starts
  the back-off to the next. A landing within the deadband lets the drift
  loop reset the back-off. The member stays on the room after one reload
  and its hold, about 7 to 9 s of a still frame on production, instead of
  reloading every 20 to 30 s. The threshold stays the server's 1 s: a
  held reload lands within the deadband, so it fixes any drift past it.
- **Logs** (`[WP]`, section 11): `remux reload aim` (room, origin, ahead,
  expectedStartMs, attempt), the player's `party reload` (aim true),
  `remux reload opened` (origin, landed, room, ahead, startMs), `remux
  hold` (holdAt, room, waitMs), the player's `holding` and `hold ended`
  (reload true), `remux hold plays` (holdAt, room, heldMs), and the
  fallbacks `remux reload opened behind the room; playing, the next
  reload waits for the budget`, `remux reload showed no landing;
  playing`, and `remux hold ended by the player`.

Late joins and barriers use an ordinary seek (sections 7.4 and 7.6).
A complete remux seeks locally inside its window and reanchors without
lead-in outside it. Only a growing remux requests lead-in on a reanchor
to a positive position. The held correction above skips that lead-in.
Section 13 records where the growing playlist opened on production.

**Reload budget** (`RoomReloadBudget`): one at a time; the next 10 s after
the last one played, doubling to 60 s; a reload that never lands is stale
after 30 s; each aims ahead by the previous load's time, at most 10 s;
landed means within −0.4 to +2 s; drift under 0.4 s resets the back-off.
A copy remux's held reload aims as above instead, and counts as played
when its hold ends.

The server re-sends a correction every 10 s or so while a member stays
over 1 s off; executing one is idempotent.

### 7.6 Late join and background

A member joining a playing room loads paused at the snapshot's anchor and
attaches; the server's sync command does the rest. On an in-place plan
that first command overshoots and holds (section 7.5), so the member
starts playing on the room position instead of a load's or a seek's time
plus a keyframe gap behind it. On a remux with limited seeking the Roku
seeks to the room and realigns once. On the growing 4K remux the reanchor
landed at the stream's origin, 10 s short (section 13). The Roku has no
background: Home closes the app and the socket with it. Roku's own
overlays over the player do not pause the room.

## 8. Playback

### 8.1 Start

The room's playback uses the normal protocol v3 start
(`source/playback/capabilities.bs`) with `file_id` = `selected_file_id`,
`start_position` = the anchor, no resume rewind, `allow_alternate_versions`
false, mounted paused. The room's pause usually arrives while the Video
node still opens the content. A Roku node paused then reports paused,
then buffering again, and never plays: its load is never playable, so the
member neither reports nor may press Play, and a play that comes later
does not resume it. So a load that has not yet played takes the room's
pause at its first frame (`watchparty.player.pausesNow`), and the room's
play resumes a node the player paused that still says buffering
(`watchparty.player.resumesOnPlay`). Before this every direct start waited
for the 20 s no-progress reload, and a host who rejoined a paused room
stayed "joining" with Play ignored. `PlaybackStartBody` admits no
`library_id`
(`additionalProperties` false), so `selected_library_id` travels only in
the player's entry. A plan whose `effective_media_file_id` names another
file fails with "The Watch Party's selected media version is
unavailable." and stops its session; so does a watch projection that does
not list the room's file.

When preparing the next episode the normal start additionally sends
`watch_party_preparation {room_id,transition_id}`. The player mutes the
Video node and covers the picture before loading. A first frame followed
by a confirmed pause qualifies the player for readiness. A paused node
that has never played cannot report ready. The countdown uses server
time. Only the room's scheduled command uncovers and resumes the loaded
video. The first advancing position after release sends
`party_started {session_id}` for the attached session. If a seek or reload
intervenes, the player waits for movement from the settled position on
the current load. Progress reports and local viewing updates wait for
this point. Cancellation closes the prepared session through the existing
player exit path.

### 8.2 Sessions

A new `selection_revision`, a replan, or a reload makes a new playback
session, which the client attaches again. Progress and stop reporting
follow spec section 9.5 as for any session.

### 8.3 Source fallback

With `watch_party_source_fallback_v1`, a start refused for
`no_alternate_version`, `hdr_transcode_unsupported`,
`subtitle_conversion_unsupported`, or `transcoding_disabled` sends
`POST /rooms/{id}/source-fallback {selection_revision, failed_file_id,
reason}`. The room moves every member to a new revision.

## 9. Interactions

- **SiloControl.** A phone controlling the Roku during a party gets the
  room's permissions: play and pause per `self_can_control_transport`,
  seek per `self_can_seek`, through `transport_request`. Launch, replace,
  and play-next are refused with "This Watch Party does not allow this
  playback action." A phone's Stop leaves the party, as on tvOS
  (`PlayerViewModel.swift:10323`). The rules go in
  `source/control/policy.bs`.
- **Deep links.** A deep link during a party leaves it and plays the link:
  Roku requires a deep link to play at once (criterion 5.2), and the room
  cannot play another title for one member. tvOS has no equivalent to
  compare.
- **Playback in the app.** Local Play, Resume, Start Over, Shuffle and TV
  channels ask before leaving a room. Cancel restores focus. Confirm leaves
  and starts the requested title or channel if the same viewer, room and
  page are still active.
  Direct to Play links and the room's own player proceed immediately.
- **Profile, server, sign-out.** Each leaves the party first. Room
  updates the task published before a leave (another title's, a deep
  link's, or an identity change's) open no party player afterwards:
  AppScene ignores their opens and replaces until the task's room names
  no room, so a room that was playing cannot put its player over the new
  title.
- **Diagnostics.** The log records room ID, revision, command IDs, drift,
  corrections, and reconnects, never codes, tickets, or proofs (spec
  section 11.1).

## 10. Roku differences from tvOS

| tvOS | Roku | Reason |
| --- | --- | --- |
| Watch Party is a per-device Extra Features toggle, off in Release | On in every build | Owner's decision (D-10) |
| Drift of 0.4–5 s closes by rate on iOS; tvOS seeks | Seeks, as tvOS | `Video` has no rate |
| A room seek lands on its target | It lands on the keyframe at or before it; a guest more than 1 s short plays muted to the target and pauses there before it acknowledges (section 7.4) | `Video.seek` has no exact mode (W0-2) |
| Join field "Party code or invite link" on the system keyboard | "Join with a code" opens an 8-slot code keypad (`ABCDEFGHJKLMNPQRSTUVWXYZ23456789`, 8 keys per row), as Android TV's `TvJoinCodeDialog` | Typing a URL on a remote is impractical, and a Roku cannot receive a link to paste |
| Invitation links open the party | None | A Roku has no URL handler; Roku deep links carry only `contentId` and `mediaType` |
| Episode-rail context item | Series detail More only | Roku's episode rail has no context menu (spec section 5.9) |
| Long press on a ballot or strip card | Options (`*`) | Roku has no press and hold (spec section 5.9) |
| "Suggest to Party" during playback opens the page and does nothing | Opens the page with "You can suggest titles from the party's lobby." | A silent no-op reads as a fault |
| A refused press is dropped silently | "Only the host can seek." / "Only the host can play or pause." for 3 s, as Android TV | A remote press with no response reads as a fault |
| The ended and replaced messages show only if the Watch Party page is on the stack | The app opens the Watch Party page with the message | Otherwise the viewer lands on Home with no explanation |
| Without a clock the player waits silently | "Waiting for party timing. If this continues, leave and rejoin." after 3 s, as Android TV | Same |
| The background keeps the party player | Home closes the app and leaves the party; a host's room holds 2 minutes | No background execution without Instant Resume |
| The code in monospaced type | Inter Bold, as letter sign-in codes are (spec section 5.9), with hair spaces between its characters | No monospaced face ships, and the tabular face holds only timecode characters (`fonts/SOURCE`), while a party code is letters and digits |
| Blurred episode stills | The small-decode blur (spec section 5.9) | SceneGraph has no blur |
| A poster standing in for the lobby's backdrop is blurred at radius 28 | The small-decode blur, at 70% | Same |
| The picker's confirm page scrolls, Who's Seen It under the buttons | Who's Seen It sits to the right of the overview; the page does not scroll | Nothing on the page takes focus but its buttons, so a scroll could not be reached |
| A guest's strip shows only their own suggestions as focusable | The strip takes focus when any card in it can be queued or removed; OK does nothing on the others | A RowList cannot skip items |
| A suggestion of an episode shows its poster unless the profile's spoiler setting hides it by its watch state | Blurred whenever the profile hides unwatched episode images | A suggestion carries no watch state |
| Pill buttons carry SF Symbols (play, plus, checkmark) | Play on Start and Return to playback, a check or plus on the confirm button; the others none | The app's glyph set (`images/detail`, `images/firstrun`) |
| The picker's shelves sit under a Skyline hero | The shelves alone, under the top strip | The hero belongs to Home's feed; section 4.8 names the shelves only |
| The lobby shows every member's seat | As many seats as fit left of the buttons | tvOS's row has no scroll on a TV either; a Roku draws no overflow |
| Buffering the next episode | Pause only after the first frame under a muted opaque cover | Roku Video provides no reliable playable range and can stall if paused during open |
| Hide for me | Options (*) or the visible action in the picker | Roku remotes provide a dedicated Options key |
| Direct to Play | A deep link leaves the party and opens playback immediately | Roku criterion 5.2 |

## 11. Components

| Part | Where | Owns |
| --- | --- | --- |
| Room task | `components/tasks/RoomTask` | Runs the room session's decisions: the socket, HTTP through the bridge, the recent party's registry section, logs, and output fields. Its header comment is the field contract |
| API bridge | `components/tasks/RoomApiBridge` | A render-thread node that sends the task's requests through `api.send` and returns each result envelope to the task, since a task cannot read a `RequestHandle`'s result |
| Room session | `source/watchparty/session.bs` | Every rule the task runs, as pure functions over one state: support, entering, the connection order and reconnects, pings, frames, endings, host commands, suggestions, picker, Who's Seen It, and the outputs |
| Room logic | `source/watchparty/` | `time` (RFC 3339 to epoch milliseconds, the anchored clock), `clock` (offset estimator), `wire` (frames, messages, IDs, snapshots, capabilities), `room` (snapshot acceptance, derived facts), `sync` (attach, command timing, readiness, a barrier's tolerance, stalls, reports, corrections), `landing` (a seek's real landing and a barrier's roll, run by the player), `catchup` (seek-only decisions, reload budget), `connection` (reconnect pacing, endings), `lobby` and `votes` (section 4's rules as locale keys), `recent` (section 4.3), `socket` (the `roWebSocket` adapter) |
| REST | `source/api/watchParty.bs` | The routes in section 5 as requests for the shared client |
| Room session owner | `components/AppSceneWatchParty.bs`, rules in `source/watchparty/app.bs` | One `RoomTask` and one `RoomApiBridge` per app run, the Task published as `m.global.roomTask`; the Task's only observer, publishing its changes to `m.global.roomRelay`; sets `identity` on every session change; forgets a removed server's recent party; opens, replaces, and closes the party player; shows the Watch Party page when the party ends; opens the room's player for the page's "Return to playback"; creates and closes the room panel (Hooks, below) |
| Relay | `components/screens/watchParty/PartyRelay` and `PartyFeed`, `room.bs` | AppScene's changes of the Task's outputs to each subscribed feed that wants them (Hooks, below) |
| Watch Party page, lobby, ballot, invite, options | `components/screens/watchParty/` | Section 4: `WatchPartyScreen` (route `watchParty`), `PartyLobby` (and its rails and overlays scripts), `PartyKeypad`, `PartyInvite`, `PartyOptions`, `PartySeat`, `PartyCard`, `PartyButton`, `PartyBanner`, `PartyBackdrop`; `room.bs` reads the room Task and subscribes their feeds |
| Room panel | `components/screens/watchParty/WatchPartyPanel` | Section 4.10: the lobby over the player, which AppScene creates, starts, and closes (Hooks below) |
| Screen rules | `source/watchparty/page.bs`, `keypad.bs`, `picker.bs` | The page's controls, entering from a title, the lobby's focus and context, menus, the invitation's link, options, the confirm button, Who's Seen It, the keypad, and the picker's shelves and routing, as pure functions |
| Entry points | `source/home/shell.bs` and `components/screens/home/shell.bs`; `source/catalog/personal.bs` and `components/screens/detail/DetailPersonal.bs` | The avatar menu's Watch Party row and the detail page's More row (section 4.1) |
| Picker | `components/screens/watchParty/picker/` | Section 4.8, reusing Home rows, Search, and the episode rail |
| Art | `scripts/watch-party-art.py` into `images/watchparty/` | The seat shade and rings, the ballot's add card, and the backdrop's gradients |
| Player | `components/player/PlayerParty.bs`, rules in `source/watchparty/player.bs` and `landing.bs`; the session reducer's party mode in `source/playback/session.bs` | Room start, Back to the panel, status pill, permissions, executing `playerCommand` on the render thread, a seek's real landing and a barrier's muted roll (section 7.4), and a hold, a copy remux's held reload included (section 7.5) |
| SiloControl in a party | `source/control/policy.bs` (`partyControl`, `partyOffer`), `components/player/PlayerRemote.bs`, `components/AppSceneControl.bs` | Section 9 |
| Recent party | `source/watchparty/recent.bs` | Section 4.3, in its own 1 KB registry section `silo.party`, which only the room task writes. The session's own section keeps to 15 KB, above its largest record, so the app's five sections fit Roku's 32 KB |

The room task waits on its message port with a timeout to the next due
event (a command's `execute_at`, a report, a ping, a retry; every 250 ms
while the room plays), so commands reach the render thread on time
without a busy loop. A due command that cannot run yet (held up to 5 s
behind a seek or load, or waiting for a clock) is checked again at that
tick, or at the hold's end when sooner; a new `playerSample` wakes the
task at once. The task decides every correction from the
player's samples (`playerSample`); the render thread only executes the
`playerCommand` it is given, at once, and reports what the player does.
W0-3 measures that hop.

**Field contract** (in full in `components/tasks/RoomTask.bs`). Inputs:
`identity` (`{server, account, profile, borrowed}`), `command` (`{kind,
tag?, ...}`: `checkSupport`, `create`, `join`, `rejoin`, `leave`, `end`,
`select`, `stage`, `playNow`, `start`, `stop`, `policy`, `mode`,
`promote`, `suggest`, `vote`, `unvote`, `removeSuggestion`,
`refreshSuggestions`, `memberState`, `picker`, `lobbyReady`,
`transportRequest`, `sourceFallback`, `noteTitle`, `forgetRecent`,
`clearError`), `playerSample` (`{sessionId, revision, position,
duration, playing, wantsPlay, playable, stalled, seeking (until a seek's
real landing shows, a barrier's roll ends, and a hold plays), holding
(paused in a hold, section 7.5), landed and landedSeq (where the last
measured seek really landed, and its `playerCommand.seq`), atEnd,
planInPlace, commandSeq (the last `playerCommand.seq` it ran)}`), and
`session` (`{sessionId, revision}` or `{}`). Outputs: `ready`, `room` (the normalized snapshot), `connection`,
`support`, `sync` (the player's view: attached, catching up, syncing,
waiting for a clock, the held seek target, permissions), `suggestions`,
`memberState`, `picker`, `recent`, `busy`, and the one-shot
`playerCommand` (`{seq, commandId, seek, reload, playing, settle?,
hold?}`, `settle` only on a barrier's seek: section 7.4; `hold` only on
an overshoot's seek or, with `reload`, a copy remux's held reload: section
7.5), `notice`,
`result`, and `ended`. Strings are locale keys (`watchParty.*` in
`locale/en_US/strings.json`), never text, except a server's own error
message.

**Requests.** Start, selection, and promote carry `once` (source/api/
request.bs): the account session still refreshes the token on a `401`
but answers the request with it instead of sending it again, and the
room session reads the room back after an uncertain answer. The room
read and the writes whose answer carries the room proof or a ticket, and
the join, whose body carries the code, are marked `secret` and never pass
through a file: ApiTask reads a secret `GET`'s answer as a string
(`AsyncGetToString`) and sends a secret write's body from one. Such an
answer, like any secret answer, meets the 2 MiB budget only once it has
arrived, before it is parsed: without a file nothing measures it while
it downloads, and the room read declares no length to judge (the server
gzips it). The comment at `AsyncGetToString` in `ApiTask.bs` has the
reasons.

**Socket.** `source/watchparty/socket.bs` follows W0-1 (section 2.1): it
sets the subprotocols with `SetProtocols` only, leaves
`SetAutoPingReply` at its default, verifies `wss://` with the system CA
bundle, opens with `Open(0)` and waits for the opened event, and maps
event types 1 (opened, with `GetSelectedProtocol()`), 2 (closed), 3
(error), and 5 (text). An opened socket that names no protocol, or
another, ends the attempt. Each socket's handle keeps its own state:
events after its closed are ignored, and the room task releases a socket
as soon as it closes. A socket the task closed itself still owes the
closed event its release posts, which the task consumes by socket ID, so
a new socket that reuses the ID never reads it as its own. This expects
Roku to post one closed per socket, on the server's close or on the
release of a socket the task closed; the rig has not confirmed it. An
owed closed not seen within 10 s of the release is no longer awaited, and
a socket that neither opens nor closes within 15 s of its open counts as
closed (section 6.4), so a closed Roku never posts, or one consumed for
the wrong socket, cannot leave the party stuck.

**Liveness.** The server pings every 20 s and answers the client's JSON
pings (at least every 15 s) with a text pong. A connected socket that has
shown activity from the server (event types 5, 7, or 8: text, ping, or
pong) and then none for 50 s (`QUIET_MS`) is closed and reconnected.
Type 4 (message sent) never counts: it comes for every frame the client
writes, the automatic pongs included, so it goes on over a path that is
writable but dead. A socket that never shows any is never judged by it,
so a Roku OS that raises none of these keeps its sockets. On Roku OS
16.0.4 the server's empty pings each raise a type 7 event and the
automatic pong a type 4 (rig, W0-1 in a real room).

**Hooks** (between AppScene, the room Task, the screens, the room panel,
and the player):

- *The room Task.* `m.global.roomTask` is the app run's one `RoomTask`,
  for every screen, the panel, and the player to set `command` on (with
  tags of their own, `components/screens/watchParty/room.bs`) and to read
  as it is now; without it, or before it is set, Watch Party shows
  nowhere (no avatar row, no More row, the page says it is unavailable).
  AppScene alone sets `identity`; the party player alone sets
  `playerSample` and `session`. Commands set before its `ready` are lost;
  AppScene queues its own.
- *One observer.* AppScene alone observes the Task (implementation plan
  section 4.2; `apiRequest` is its own `RoomApiBridge`'s). For each change
  of an output but `ready` it acts first (`room`: open, replace, or close
  the party player; `ended`: the page with the message), then publishes
  `{ field, data }` to the app's `PartyRelay` (`m.global.roomRelay`). A
  screen, the panel's lobby, the picker, and the player each subscribe a
  `PartyFeed` of their own naming the outputs they want (`partyObserve`),
  observe only that feed, and unsubscribe it as they go, so nothing else
  observes the Task and nothing unobserves a shared field.
- *Entry points.* The avatar menu and a title's More menu read the Task's
  `support.state` (`"available"`) and `room` as they open. The More row
  sends nothing itself: it pushes the page with `{ entry }`, and the page
  decides with `watchparty.lobby.entryAction` against the room it sees
  then.
- *The page.* Route `nav.route.WATCH_PARTY` (`"watchParty"`), component
  `nav.route.WATCH_PARTY_COMPONENT` (`WatchPartyScreen`), with:
  - `{}` from the avatar menu, and from AppScene in place of the party
    player when the room returns to the lobby with no Watch Party page
    beneath (the page shows the lobby at once);
  - `{ entry }` from a title's More item (`WatchPartyScreen.xml` lists its
    fields);
  - `{ message, rejoin }` from AppScene when the party ends for this
    device (section 4.11), in place of a player or a Watch Party page on
    top, and of a Watch Party page directly beneath that player, else
    over what shows (`watchparty.app.endedPlacement`): `message` the `ended` event's
    locale key, `rejoin` `"none"` (no Rejoin row, whatever `recent` still
    says), `"rejoin"`, or `"continueHere"` (the row reads "Continue
    here"), until the viewer acts (`watchparty.page.recentFor`). Focus
    goes to Rejoin as it appears until the viewer moves it.

  A build without the component shows the placeholder screen.
- *Return to playback on the page.* A member of a playing room whose
  player is not open sees "Return to playback" on the page's lobby; it
  calls `AppScene.watchPartyReturnToPlayback()`, which opens the room's
  player over the page at the room's anchor (the room's sync command
  aligns it, section 7.6), or pops the page when the party player lies
  directly beneath it (`watchparty.app.returnToPlayback`).
- *The room panel.* `AppScene.watchPartyPanel` (`assocarray`,
  `alwaysNotify`), `{ open, reason }`. The party player sets `{ open:
  true, reason: "back" | "error" }` where its Back ladder would close it
  and from the error screen's Go Back. AppScene creates
  `nav.route.WATCH_PARTY_PANEL_COMPONENT` (`WatchPartyPanel`) in its
  `watchPartyLayer` over the player, sets its `owner` (the player's, so
  its catalog reads go with the player) and `lowTier`, and calls its
  `start()`, which builds the lobby (mode `"panel"`) and gives it focus.
  The panel sets `dismissed` once: `"returnToPlayback"` (the button, or
  Back with nothing open over the lobby) or `"left"` (the room output
  emptied). AppScene then sets `{ open: false, reason }`; it also does for
  Back that reaches it with the panel open, and when the player or the
  party closes (`"closed"`). On `{ open: false }` AppScene calls the
  panel's `release()`, removes it, and calls the player's
  `partyPanelClosed()`, which takes focus back; the player takes no focus
  while the panel is open. The panel's lobby offers "Return everyone to
  lobby" instead of "Return to playback" once the Task's `sync.atEnd`
  says this member's player is parked at the end of the file
  (`watchparty.page.panelAtEnd`); the room's return to the lobby then
  closes the panel and the player.
- *The party player.* A `nav.route.PLAYER` entry whose params carry
  `party` (`watchparty.app.playerParams`); AppScene opens it, replaces it
  for a new selection revision, and closes it with its `partyClose()`.
  It follows `playerCommand`, `sync`, `connection`, and `notice` through
  its feed, and executes each `playerCommand` at once (below).
- *Notices.* `notice.scope` `"page"` (the page without a party),
  `"lobby"` (the page's lobby and the panel's), or `"player"` (the
  player's 3 s notice).
- *`sync.atEnd`* (in the Task's `sync` output): this member's player is
  parked at the end of the file.

**Decisions made while building.** A reconnect that gives up (six
failures and 150 s without a healthy socket) ends the party with the
"expired" message and keeps Rejoin; section 4.11 has no row for it. A
late joiner waits paused while its first realigning seek lands, then
seeks once more aimed ahead by that seek's time when the room moved more
than 0.4 s, then plays; a seek that never shows as landed is given up
after 5 s.

The player's part:

- The room player is a `nav.route.PLAYER` entry whose params carry
  `party` (`watchparty.app.playerParams`). AppScene opens it when the
  room plays a file, over whatever shows (replacing a player on top), and
  replaces it for a new selection revision or another room; the new
  entry is a new playback session (section 8.2). After a leave it opens
  and replaces nothing until the room output names no room
  (`watchparty.app.roomAction`'s `leaving`).
- The session reducer's party mode (`playback.session.create`'s `party`)
  parks the end of the file: the Video node's finished leaves the session
  open, paused at the end, and the player reports `atEnd`. A finished
  within 5 s of the runtime is the end even for a load that has not
  played (a reload aimed ahead near the end, clamped to it). A finished
  short of the end reloads where it stopped (tvOS's premature end of
  file), at most twice at one position (within 5 s); the third parks the
  member there as at the end, until the room's next seek or reload. A
  room seek on a member at the end is a reload there, since the
  finished content takes no seek; a play without a seek leaves it at the
  end.
- `planInPlace` is true for `original_http`, `server_transcode_hls`, and
  a `server_remux_*` delivery whose timeline seeks anywhere (a complete
  playlist from 0 to the source's end), and false for any other copy
  remux: a growing playlist, or a complete one whose window a correction
  may fall outside, from a resume point or with a playlist that ends
  early (section 7.5; spec section 5.7).
- The player executes `playerCommand` at once, the play state first and
  then the seek, through the session reducer (`seekTo`, or `partyReload`
  for a correction reload: a local reload of the plan where the timeline
  allows one, else a `seek_reanchor`; a held one, `aim`, asks for its
  position with no lead-in and leaves its load's start unchecked, section
  7.5). A held reload's settle (`watchparty.landing.begin`'s `reload`)
  notes positions only once a later load than the session had at the
  command is on the node and has played, and the old content's error or
  finished does not end it. The room's play state is the
  reducer's play intent, so the loads it opens follow it. A Video node
  that plays while the room wants it paused (a seek Roku resumed) pauses
  again, except while a barrier's settle plays it muted (section 7.4) or a
  hold's seek plays it muted to find its landing (section 7.5); one whose
  hold's pause lands after the room's play resumes, since a short hold's
  play can reach the player before the node reports the pause. A
  seek's sample says seeking until the node shows its real landing
  (`watchparty.landing`); a paused member's seek counts as landed when the
  node reports paused again, or 3 s after it ran. These need the device to
  confirm.
- Samples go to the task on every chrome refresh when what the task
  decides from changed, and at least every 500 ms (a 250 ms timer).
- Off in a party: solo Up Next, solo autoplay, On Deck, and the Auto-play next
  toggle; auto-skip of recaps and credits; the intro's automatic skip
  (tvOS's `introSkipMode`: the pill for a member who may seek, none for
  one who may not); the buffering card and quality step-downs (the
  reducer runs the buffering controller in `never` mode, which also sends
  `learned_limit: "ignore"`). The Roku player has no network-change
  replans or version menu to turn off; a party intent never shuffles.
- Every seek (scrub, skips, Replay, chapters, voice, the skip pills)
  passes `partyTransport`, and play and pause `togglePause`, so each becomes a
  `transportRequest` the player checks against `sync.canSeek` and
  `sync.canPlayPause` first. A refused press shows its notice for 3 s,
  after the scrub UI it may have shown.
- The status pill reads, in order, "Reconnecting to the party…" (the
  task's connection is reconnecting), "Waiting for party timing…", and
  "Syncing with the party…" (the room waits, this member catches up, or
  the player seeks, settles a seek's landing, loads, or stalls), each
  after it has held 500 ms.
- A start refused for one of section 8.3's reasons sends `sourceFallback`
  once per player.
- SiloControl: a launch during a party answers `error command_failed`
  with "This Watch Party does not allow this playback action."; so does
  a handoff offer for another profile (`handoff_cancel handoff_failed`),
  since its borrowed identity would leave the party. A handoff for
  another profile begun before the party ends the same way when the room
  names a party while it waits for the phone, or when the phone
  approves it during one; only one whose `borrow` is already sent
  finishes, and its identity leaves the party. Controls follow
  `silocontrol.policy.partyControl`.
- Every player that is not the room's sends `leave` before it opens:
  AppScene's `navPush` and `navReplace` pass each `nav.route.PLAYER`
  entry to `watchPartyBeforePlay` (a deep link's, a phone's launch, and
  every screen's), and the player calls it for Up Next's next item,
  which starts in the same entry. The guide checks inline live channels
  through `navLivePlay` before requesting a stream. `watchparty.app.beforePlay` decides:
  `leave` in a party, `guard` (no second leave, but the room's queued
  updates open nothing) while a leave is under way or AppScene's last
  room still names one, and `none` for the room's own player.
- A phone's mute or volume during a barrier's roll is kept as the
  viewer's and applied when the roll ends; the phone's snapshot reports
  the viewer's mute, not the roll's.
- The diagnostics log's room lines start `[WP]` (the room task's, and
  the player's commands, transport requests, sessions, and reloads). The
  sync rules write their own as `{kind: "log"}` actions, which the room
  task logs: a copy remux's held reload's aim, opening, hold, and
  fallbacks (section 7.5).

## 12. Testing

### 12.1 Spikes (Roku Ultra 4850X, Roku OS 16.0.4)

| ID | Question | Pass |
| --- | --- | --- |
| W0-1 (ran; section 2.1) | `roWebSocket`: can the app send `Sec-WebSocket-Protocol: silo.room.v2, silo.ticket.{t}` and read the server's choice; does it answer ping frames; does `wss://` verify with the system CA bundle; how large a message arrives; does it run in a Task; what close events look like | A sandbox room socket stays open past 60 s and receives a snapshot; a 5 MB message arrives or fails cleanly |
| W0-2 (ran for direct play; section 7.4) | Where `Video.seek` lands for direct, remux, and transcode plans, and how long it takes | Landing error per plan type, to set section 7.4's acknowledgement and 7.5's in-place rule. Direct play: 0.17 to 1.56 s short (2.002 s GOP), resumes in 209 to 721 ms, the target echoed first. Copy remux seeks through `seek_reanchor`; on the Streaming Stick 27 of 28 landed 4 to 8 s past the target until the lead-in reanchor (spec section 5.7), then 14 of 14 within 1.06 s, playing 3.0 to 6.4 s after the seek. Transcode: not measured |
| W0-3 (ran on the Stick) | Delay from the task's field write at `execute_at` to the render thread's `Video` call, on the Ultra and a 1 GB device | Under 50 ms at the 95th percentile. Stick, 200 samples a run: steady playback p95 0 to 11 ms (max 52); right after direct-play seeks, while the progressive download refills, p95 58 to 86 ms (max 118). The `Video` call itself takes 3 ms or less |
| W0-4 (ran on the Stick) | Memory with the room task, the lobby, and a 200-suggestion ballot open | Within the memory monitor's budget (spec section 4) |

### 12.2 Unit tests

Rooibos specs for `source/watchparty/`, ported from Android
`RoomCatchupTest`, the rate-unsupported cases of `RoomPlaybackBindingTest`
(:667-1015), `WatchPartyWireTest`'s clock cases, and tvOS
`WatchPartyStateTests` and `WatchPartyCatchupTests`, with server-shaped
fixtures for snapshots, commands, and suggestions. Section 7.5's
overshoot and hold has its own cases in `catchup.spec.bs` (aim, estimate,
hold decisions), `landing.spec.bs` (pausing on the landing, timeouts),
`player.spec.bs` (the sample's holding), and `sync.spec.bs` (late join,
corrections, retries, report silence, and interruptions); a copy remux's
held reload in `catchup.spec.bs` (aim, learning, budget), `sync.spec.bs`
(production's reload loop, the hold, the fallback, corrections meanwhile,
timeouts), `landing.spec.bs`, `player.spec.bs`,
`tests/playback/session.spec.bs` (no lead-in, no start check), and
`tests/player/party.spec.bs` (the old content is not the landing).

### 12.3 Party matrix

The `watch-party-matrix` harness (`wpm`) gains a `roku` member: physical
only, signed in by device-code approval, joined through a development
deep link the harness launches over ECP, measured by the proxy's tap
(reported drift), ECP `query/media-player` polls, and the console's
`[WP]` lines. Roku screenshots omit the video plane, so the film's frame
barcode cannot be read from them. Rooms: a web host with the Roku; a web
host with tvOS, Android TV, and the Roku; the `stall` timeline. A Roku
member passes when its steady reported drift matches tvOS's in the same
room (`references/baseline-2026-10.md`).

### 12.4 Hardware

Section 7.5's overshoot and hold on a long-GOP direct file (FX-007,
keyframes 1.3 to 12.4 s apart): a late join (Continue here) into a
playing room and a correction after a 10 s outage, with reported drift
from the relay's tap and corrections from the server's log; and FX-001,
a copy remux, a transcode, and a barrier unchanged.

Every row of section 4 on the Ultra, hosting and as a guest, against a
server on HTTPS and one on plain HTTP; the 1 GB device once it runs Roku
OS 16.

## 13. Open decisions

| Decision | Leaning | Needs |
| --- | --- | --- |
| The host's command threshold (`HOST_COMMAND_SEEK_SECONDS`, 2 s) follows the legacy v1 host band; the v2 socket's is 10 s | Keep it until a host is measured on v2; a holding host reports nothing either way (section 7.5) | A host run on a long-GOP file |
| A member at rest or playing ahead of the room could hold where it is instead of seeking | Not built: it seeks as before | Device runs that show members ahead often |
| A Roku without `roWebSocket` | No Watch Party | Roku OS 16's release and device list |
| Children's profiles see suggestions' raw titles and posters, which the server does not filter | Show them, as tvOS does | Server owner's view |
| The lead-in reanchor (spec section 9.6) opened production's slowly grown 4K remux at the stream's origin, 10.3 to 10.6 s short, and its seek forward fell 4 to 6 s short. A party's correction reload no longer uses it (section 7.5); a late joiner's seek on a copy remux, a barrier there, and ordinary seeks on that growing playlist still do | Keep the lead-in there until measured: the sandbox's fixtures opened at the target | Device runs on production's remux for a late join, a barrier, and an ordinary seek; whether a held reload suits a barrier, where the room waits at most 10 s |
| A copy remux of a file with long keyframe gaps converges slowly: FX-021 (10.4 s gaps) took 7 corrections and about 2 minutes to settle, then held a p95 drift of 1.17 s. The 10 s remux lead-in (spec section 5.7) is shorter than the gap | Not changed: its corrections reload as on other growing playlists (section 7.5) | Device runs on FX-021 with a change to the lead-in or to how a copy remux corrects |
