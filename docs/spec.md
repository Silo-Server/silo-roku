# Silo Roku client specification

**Status:** Draft for implementation planning

**Last updated:** 2026-10-25

**Owner:** Silo Roku client

**Target:** Native Roku SceneGraph application using BrightScript

## 1. Decision summary

Silo Roku will be a native SceneGraph/BrightScript client for Silo's native
`/api/v2` API and playback protocol v3. Roku cannot run the Apple, Android,
React Native, or jellycompat client code, so none of it is reused. Consistency
with the other first-party clients comes from three things: the shared server
contract, test fixtures vendored from the server repository, and the design
reference in section 5, which records how the existing Silo TV apps look
and behave: tvOS first, and Android TV where tvOS is silent or Roku shares its
constraints (section 5.1).

The first release is deliberately small. A viewer signs in, picks a profile,
browses Movies and TV, searches, opens a title, and plays it. Everything else
waits until that path is reliable on low-memory and 4K Roku hardware.

`/api/v1` is a frozen alpha bridge that Silo 1.0 replaces with a `410 Gone`
tombstone. This client never calls `/api/v1` and contains no v1 fallback. A
server that does not serve `/api/v2` gets a "server update required" screen.

The first implementation proves the riskiest platform boundaries before
building the full browse experience:

1. On-device sign-in to a user-supplied Silo server through Roku's voice
   keyboard.
2. Protocol-v3 playback through Roku's `Video` node, with account
   authentication on every media request: file, HLS manifest, HLS segments, and
   subtitles.
3. Side-loaded subtitles and audio-track selection through replan.
4. Acceptable performance on a currently supported 512 MB Roku device.
5. Roku certification of a self-hosted client whose catalog is private to each
   installation.

Until those gates pass, the repository remains a private prototype and no
public release date is implied.

## 2. Product principles

- **Playback correctness first.** A smaller client that reliably starts,
  seeks, resumes, changes tracks, reports progress, and recovers is preferable
  to a broad client with fragile playback.
- **Match the existing TV apps.** Screen structure, navigation, focus, and
  player controls follow the Silo tvOS app, and the Android TV app where tvOS
  is silent (section 5.1). Every Roku difference is listed in section 5.9
  with its reason.
- **Server-owned decisions.** The Roku reports facts about itself; the Silo
  server selects direct play, remux, or transcode and publishes the quality
  menu. Viewer preferences come from the server's settings store, so a profile
  behaves the same on Roku as on its other devices.
- **A real ten-foot interface.** Every screen is operable using directional,
  OK, Back, Replay, Options, and play/pause input with visible, deterministic
  focus.
- **Conservative capability claims.** An unknown decoder, audio sink, subtitle
  path, or HDR mode is unsupported until it is verified on hardware.
- **Small-device discipline.** Retain only visible and near-visible artwork and
  content nodes; respond deliberately to Roku memory-monitor events.
- **No Roku-only product loopholes.** Silo's access policy, profile model, and
  permanent non-goals apply unchanged.

## 3. Release scope

### 3.1 Feasibility build

The feasibility build is sideloaded and deliberately plain. It must support:

- manual entry of a Silo server URL, checked with `GET /api/v2/system/info`;
- password sign-in through the Roku voice keyboard, token refresh, and logout;
- household profile selection and profile PIN verification;
- one API-loaded playable item;
- protocol-v3 capabilities, start, sequenced progress, stop, and one
  failure-driven replan;
- direct play and HLS playback through a `Video` node with account
  authentication on the manifest, every segment, and the subtitle sidecar;
- a diagnostic overlay containing only non-secret plan and Roku player state.

This build answers platform questions. It is not a UI prototype for release.

### 3.2 First public release

The first public release contains only what a viewer needs to find something
and watch it.

Account and setup:

- Silo servers entered as URLs, several saved at once, each keeping its
  sign-in, with Change server switching between them (section 5.4);
- sign-in with a code: a QR code and a code approved at the server's
  `/activate` page or on a phone, leading the sign-in screen (section 7.2;
  decision D-9);
- on-device password sign-in for local accounts and password-based sign-in
  providers such as LDAP;
- profile picker, profile PIN entry, and child-profile restrictions;
- creating a profile from the picker's Add profile, as the household's
  primary profile (sections 5.4 and 7.3);
- profile at launch: Profile Selection (Automatic, Every Time, After 1 Hour,
  After 12 Hours), which asks for the account first when several are saved
  (section 7.5), and, on a new TV, "Open {name} automatically?" after the
  first pick (sections 5.4 and 7.3);
- switch profile, switch server, and sign out;
- companion sign-in: a Silo phone app on the network signs a new Roku in
  from the server or sign-in screen ([`companion-pairing.md`](companion-pairing.md)).

Browse:

- Home built from the server's home sections, including the Continue Watching
  and Next Up rows the server provides;
- Home and library rows of at most 20 cards, each ending with an Explore all
  card that opens the row's full, paged page, except a Continue Watching or
  Next Up row that shows its whole list (section 5.5; added at the owner's
  request on 2026-10-28, after tvOS and Android TV);
- Home and library rows of collections, where the server has them: one
  poster card per collection, each opening that collection's page (section
  5.5; silo-server #4410, issue #92, after the web client);
- Movies and Series library tabs, each with Recommended rows, a Browse
  grid with sort, filters, and an alphabet rail, and read-only Collections
  pages;
- search across movies, series, and episodes;
- movie box sets, where the server has them (`box_sets` on
  `GET /api/v2/catalog/search/capabilities`): matching box sets ahead of
  Search's titles, a box set's page with its films in release order and
  Play for the next one, and a box set row on a movie's page (section 5.6;
  added at the owner's request on 2026-11-04, after tvOS and Android TV);
- movie detail, and series detail with season and episode lists, cast, and
  recommendations;
- a person page from the detail page's cast: biography and the person's
  movies and series, filtered by All, Movies, or Series;
- the detail page's Trailers & More rail: the item's local trailers and
  extras, which play in the player from their start;
- theme music on detail pages, when the profile turns it on for the Roku
  (`ui.theme_music_enabled`) and the server offers it
  (`GET /api/v2/catalog/themes/capabilities`);
- on the heroes, the detail page's credit line ("Directed by", "Starring")
  and the server's external ratings, Home's quality badges, and the
  profile's title-art preference (`ui.title_art`);
- the For You tab, with the server's recommendation rows, and the Calendar
  tab, with a week of releases and airings for the profile's followed,
  trending, or all titles (section 5.10);
- episode spoiler hiding: the profile's settings blur an unwatched
  episode's still and hide its description, where the server's settings
  contract serves them (section 5.6).
- AI description translation, added at the owner's request on 2026-10-28:
  when the server translates descriptions for the profile
  (`GET /api/v2/capabilities/metadata-ai`), a description missing in the
  profile's metadata language is translated on view or from the detail
  page's More menu (Translate Description), "Translated by AI" marks AI
  text, and Settings sets the profile's Metadata Language (sections 5.5,
  5.6, and 5.8.1).

Requests, shown only when the server offers them to the profile
(`GET /api/v2/requests/status`):

- the Requests page, in the avatar menu: the account's requests and the
  server's Discover rows,
  in the admin's order, with See all and the studio, network, and genre
  rows;
- a title's request page: Request, Cancel Request, Notify Me, and the
  request's status;
- My Requests, and Search's Request segment for titles the library lacks
  (section 5.11).

Personal lists:

- Watchlist and Favorites pages, opened from the For You menu, and the
  History page, opened from the avatar menu; Watchlist and Favorites show
  only when the server offers them
  (`GET /api/v2/capabilities/personal-lists`);
- the detail page's Watchlist button and More menu: add to or remove from
  the Watchlist and Favorites, and mark a movie, a series, the season shown,
  or the episode Play plays watched or unwatched;
- Options (*) on a list page's card removes it from that list, or its
  watches from History.

Play:

- play, resume, or start over from server watch state;
- the version, audio track, and subtitle to start with, chosen on the detail
  page (section 5.6), with audio and subtitle picks saved to the server's
  track preferences (section 8.5);
- direct play, HLS remux, and HLS transcode, as protocol v3 plans them;
- play/pause, skip, the rate ladder, scrubbing, Replay, and stop;
- seek-preview thumbnails (trickplay) from the server's sprite sheets;
- chapters from the watch projection: Chapters cards in the Playback menu
  that seek to a chapter, the chapter playing in Info, and ticks on the
  scrubber (section 5.7);
- audio, subtitle, and quality selection through replan;
- Search Subtitles… in the player's Subtitles menu: the server's subtitle
  providers searched for the playing file in a language the viewer picks,
  and the result chosen downloaded and turned on, when the server offers
  it (`GET /api/v2/subtitles/providers/status`, section 5.7);
- Skip Intro, Skip Recap, and Skip Credits using server markers, with the
  profile's recap and credits auto-skip (`playback.auto_skip_recap`,
  `playback.auto_skip_credits`);
- Up Next near the end of every movie and episode, which autoplays the
  next episode and offers On Deck items for the viewer to choose;
- Shuffle of a library from Browse, of a collection from its page, and of
  a series or the season shown from a series' More menu, when the server
  offers it
  (`GET /api/v2/shuffles/capabilities`); Up Next offers the shuffle's
  picks;
- periodic and final progress reporting;
- the profile's server-stored playback preferences (section 8.5).

Platform:

- deep links and Direct to Play as Roku certification requires;
- Roku's caption and accessibility settings respected;
- the SiloControl receiver: a Silo phone app on the network controls
  playback, launches titles, and hands off its profile
  ([`silocontrol.md`](silocontrol.md)), on in every build since 2026-10-25
  (decision D-7, section 15). The receiver can collect a phone's approved
  profile as soon as the phone signals approval. It shows the incoming title
  through the player’s first playing frame. Low memory devices and Audio
  Guide users get the same status without motion. Phones that negotiate
  context actions can press the current skip or Up Next buttons. Command
  receipts report acceptance and protect the next title from stale controls;
- the Roku as a destination for playback moves and synchronized groups
  when the signed in server advertises support. The channel must be open
  on the same viewer profile. An occupied screen refuses a new transfer.
  The receiver waits for a matching playback session and a presented frame,
  or for a confirmed stop, before reporting success. Group playback uses
  scheduled commands and limited correction seeks. The Roku cannot adjust
  playback rate or set a volume level ([receiver details](silocontrol.md#server-playback-destinations));
- Watch Party on Roku OS 16 or later. Host or join, choose a title or
  vote, then watch in sync. Servers advertising `party_upgrades` support
  shared bookmarks, personal picks, manual skips for permitted guests,
  activity notices and a countdown that prepares the next episode. Roku
  honors the device autoplay setting and confirms a paused first frame
  because Video exposes no reliable buffered range (decision D-10,
  [`watch-party.md`](watch-party.md)).

Section 5 describes how each of these looks and behaves.

### 3.3 After the first release

The owner chose this list on 2026-10-26 (decision D-8 in
[`implementation-assumptions.md`](implementation-assumptions.md)), after
comparing the Roku client with the tvOS and Android TV apps (silo-apple
`2c8f2e1b`, silo-android `9867edfa4`). The order is not set. Each item names
the Silo TV app that already ships it; that app is the reference when the
item is built, tvOS first where both have it (section 5.1).

Planned:

- a sleep timer in the video player (Android TV; tvOS sets one only in its
  audio player);
- the marker on AI-translated subtitle tracks (Android TV);
- profile editing (Android TV); profile creation has shipped (section 3.2).

Added on 2026-12-02, outside decision D-8, and built since:

- TV channels: the channel guide and the player's channel mode, for the
  channels the server's administrator configured (scheduled library channels
  first, then tuner and playlist channels). The client reads the server's
  `/api/v2/tv` routes, shows no TV entry unless the server's capability says
  it is available to the profile, and has no source setup (section 3.4). The
  server owns tuner and playlist configuration. Section 5.12 covers the
  guide, playback of scheduled files and playback through live sessions.

Not decided yet, and deferred until the owner chooses:

- audio delay (Android TV) and subtitle delay (tvOS, Android TV);
- subtitle translation and sync (tvOS, Android TV);
- local-network discovery of Silo servers (tvOS, Android TV), and DIAL;
- Home row editing (Android TV);
- Home's hero line for the focused item's air date and cast, which costs an
  item read per card the viewer rests on.

Roku platform work, still deferred:

- remote (YouTube) trailers in Trailers & More, which tvOS and Android TV
  open in the YouTube app: criterion 5.3 rules that out, and the server
  gives only the video's site and key, no stream it hosts or relays
  (section 5.9);
- SiloControl's Require Pairing (the `sealed` level), offered only in
  development builds until the phone apps speak it, and cross-server handoff
  ([`silocontrol.md`](silocontrol.md) section 13);
- Roku Search feed and Continue Watching integration;
- theme catalog integration beyond server branding.

Settings for features this client does not implement stay out of Settings;
supported settings are available there (section 5.8.1).

### 3.4 Excluded from the first release

- browser-based (OIDC/OAuth) sign-in and account sign-up (section 7.2);
- music and audiobooks (decision D-8), although tvOS and Android TV play
  them;
- a notifications inbox, and collection creation and editing, which no Silo
  TV app offers;
- ebooks, comics, and document reading;
- downloads or offline playback;
- Silo server first-run setup and administration;
- library creation, scanning, metadata editing, or user management;
- plugin administration surfaces;
- playback speed and the Aspect choice in the player's Playback menu (tvOS,
  Android TV), which Roku has no supported way to draw (section 5.9);
- recordings (DVR) and offline copies of a live channel;
- adding or editing a tuner, a playlist source or guide data on the device,
  and any field that takes a stream address: sources are configured in the
  server's web admin;
- `.strm` files or arbitrary remote stream playback.

The last three are permanent Silo non-goals, not deferrals; the server's
`docs/non-goals.md` lists them with the reasons.

## 4. Roku platform baseline

The first implementation uses:

- one `roSGScreen` and a single root `Scene`;
- SceneGraph XML for visual components and BrightScript for behavior;
- `Task` nodes for API and other blocking work;
- `RowList`, `MarkupGrid`, and small custom components for browse surfaces;
- the SceneGraph `Video` node for VOD playback;
- `roDeviceInfo` capability probes, especially `CanDecodeVideo()` and
  `CanDecodeAudio()`, rather than model lookup tables;
- `roRegistrySection` for the active server, installation ID, last profile,
  Profile Selection, and tokens, and a second section for the other saved
  servers and theirs;
- Roku voice keyboards for every username, password, and PIN field, as
  certification criterion 4.12 requires;
- an FHD (1920×1080) layout. Roku scales it for HD devices, which include the
  current 512 MB models.

Roku's Static Analysis rules fix the platform floor. The manifest declares
`rsg_version=1.3`, the Developer Dashboard's Package page sets a minimum
firmware version of 15.1.0 (it is not a manifest key; release checklist
section 3), and the app registers for the memory monitor APIs
(`roAppMemoryMonitor`). Roku's Static Analysis page schedules all three to
become publishing-blocking errors on 2026-10-01.
Memory threshold events arrive only from Roku OS 15.2, so the client also
handles the general low-memory event. The package must stay within Roku's
4 MB limit. The support claim covers every model that runs the minimum Roku OS
and must be backed by real-device testing.

Development uses Developer Mode sideloading (one sideloaded app per device),
then a Roku beta app (up to 20 testers per app, 120-day lifetime, no
certification), then public submission. App Behavior Analysis runs only on a
public app, not a beta.

Tooling:

- BrighterScript (`.bs` sources) for compilation and checks, with `bslint` and
  `brighterscript-formatter`;
- `scripts/sideload.sh` for sideloading, which keeps the device password off the
  command line (`roku-deploy` only if signed `.pkg` builds need it);
- Rooibos for unit tests, run headless under `brs-node` in CI and on device for
  suites that need real threads or platform events;
- `scripts/check-thread-rules.js` in CI, which fails when a script on the
  render thread creates a component Roku allows only in a Task node or on the
  main thread: `brs-node` does not enforce Roku's thread rules, and
  hardware run 25's app stopped on one (assumption AG-237);
- Roku Static Analysis (`sca-cmd` locally, and the dashboard on submission);
- the Roku Deep Linking Tester and App Behavior Analysis before release.

Official platform references:

- [Roku app structure and languages](https://developer.roku.com/dev/docs/getting-started)
- [SceneGraph](https://developer.roku.com/dev/docs/scenegraph)
- [Video node](https://developer.roku.com/dev/docs/video)
- [Streaming formats and codecs](https://developer.roku.com/dev/docs/media)
- [Closed captions](https://developer.roku.com/docs/specs/media/closed-caption.md)
- [Device capabilities](https://developer.roku.com/dev/docs/ifdeviceinfo)
- [Memory monitor](https://developer.roku.com/dev/docs/roappmemorymonitor)
- [Manifest](https://developer.roku.com/dev/docs/channel-manifest)
- [Static Analysis](https://developer.roku.com/dev/docs/static-analysis-tool)
- [On-device authentication](https://developer.roku.com/docs/developer-program/authentication/authentication-and-linking.md)
- [Deep linking](https://developer.roku.com/docs/developer-program/discovery/implementing-deep-linking.md)
- [Certification criteria](https://developer.roku.com/docs/developer-program/certification/certification.md)
- [Certification tests](https://developer.roku.com/dev/docs/cert-tests)
- [Publishing and beta apps](https://developer.roku.com/docs/developer-program/publishing/channel-publishing-guide.md)

## 5. UI and UX reference

### 5.1 Source and rule

The Silo tvOS app is the reference for the Roku client's layout, sizes,
typography, copy, and focus behavior (decision AG-222, D0). Roku lays out at
1920×1080, and one tvOS point is one Roku pixel. The Android TV app is
consulted only where tvOS is silent, or where Roku shares a constraint with
Android TV that tvOS does not have:

- Roku draws its own focus on low-cost hardware;
- it has no blur, material, or live shadows;
- it uses platform keyboards.

Several Android TV controls use tvOS's point values as dp, which puts them at
twice tvOS's size on screen, so Roku does not take sizes from Android TV where
tvOS gives them. Section 5.9 lists every place Roku differs from tvOS, and
why; its rows marked "To build" are places where this section already
describes the target and the code does not match it yet.

The values below were read from silo-apple `b90a86ea` and silo-android
`0545b85de` on 2026-10-23. When tvOS changes a first-release screen, this
section changes with it. Screens outside the first-release scope are not
described. Where a deferred control has a fixed place on tvOS (Collections
in the library list), Roku leaves that place free. The card captions and
detail cast and recommendations were checked against silo-apple `b514800f`
on 2026-10-25.

### 5.2 Design tokens

| Token | Value |
| --- | --- |
| Background | `#000000` |
| Surface / surface variant / raised surface | `#0A0A0A` / `#0E0F12` / `#15171C` |
| Text / secondary text | `#EDEDED` / `#EDEDED` at 60% |
| Hairlines | white at 12% (Details rows white 8%) |
| Resting chrome (chips, pills, menus) | white 7% fill, 1 px white 9% border; selected white 14% fill, white 10% border |
| Accent | none; the UI is monochrome. Errors `#FF6961`, warnings `#F4C869`, Sign Out the system red `#FF453A` at 90% |
| Progress bar | An inset capsule, as on web, iOS, tvOS, and Android: 10 px in from the card's sides and 8 px up from its foot, 4 pt on tvOS (Roku 6 px, 4 px exactly in HD); a black 55% track with a 1 px black 35% keyline and a soft shadow; a `#EDEDED` fill. Drawn over the frame and the card overlays' images (under the played dim and check), whose bottom row sits 16 px up on a card with progress |
| Font | Inter: Regular, Medium, SemiBold, Bold (Heavy and Black fall back to Bold, 5.9) |
| Side inset | 88 px for the top bar and Home hero; 80 px for row headers and Browse; 100 px on detail pages |
| Poster card | 176×264 px in rows; 260×390 in Browse; 240×360 in Search results |
| Landscape card | 360×200 px, for Continue Watching, in-progress, and "next" rows only (5.5) |
| Card gap / row spacing | 40 px / 10 px between rows (each strip has 14 px padding above and below) |
| Card corner radius | 12 px (detail episode stills 18) |
| Card focus | tvOS's outlined lift (silo-apple #973, `TVCardOutlineButtonStyle`): posters, landscape cards, episode stills, and cast portraits scale 1.05, each side by whole px, every edge of the lifted card on a whole pixel (5.9), over a shadow, black 50% with tvOS's 20 px radius, 10 px lower, with a 4 px white outline at 70% inside the card's edge (3 px in HD) that scales with it. Trailers & More cards outline without lifting. The low tier keeps the list's ring without scaling (5.9) |
| Round button (detail, 76 px) | Rest white 10%, no ring; focused pure white fill with black content, no scale |
| Pill focus | Pure white fill with black text; the Sort pill and first-run buttons use `#EDEDED`. Scale: Sort 1.04, first-run buttons 1.06, fields 1.04, others none |
| Scaled text | Roku resamples a scaled Label's glyphs, which blurs Inter's hinted stems, so on the first-run buttons, fields, and server card, the focused profile tile, and the server mark, the art scales but the text is set at the scaled size, rounded down to a whole px (a 29 px label focused at 1.06 is set at 30 px), on whole pixels (`theme.placeUnscaled`). A focused label so grows slightly less than tvOS's, and never outgrows its box |

Type sizes in px (weight), named in `theme.textStyle`:

- Home hero: title 84 (Heavy), meta line 20 (Medium, secondary), synopsis 22
  (Regular, secondary), badges 15 (SemiBold).
- Rows and cards: row title 36 (SemiBold); card title 24 (Medium; SemiBold
  white when focused); card second line 20 (Regular).
- Top bar: tab label 26 (SemiBold).
- Detail page: title 92 uppercase (Black Compressed on tvOS; Roku 84 Bold,
  5.9); metadata line 24 (Medium); synopsis 26 (Regular); credit line 23
  (Regular); section header 36 (SemiBold).
- First run: headline 88 (Heavy); body 28 (Regular).
- Profile picker: title 64 (Heavy).
- Player: title 36 (SemiBold); series line 20 (Medium).

Inter is licensed under the OFL and is what Android TV ships. Roku ships four
weights, subset to Latin, Latin Extended, Greek, Cyrillic, and Vietnamese.
Timecodes use monospaced digits.

Generated player, detail, settings, search, watched-mark, and first-run symbol
assets use two raster pixels per logical FHD pixel. Their displayed sizes
and placement remain fixed by the components; the higher-resolution source
preserves edges when scaled. Stretchable backgrounds and focus rings retain
their existing HD/FHD assets.

### 5.3 Shell, top bar, and Back

- **Top bar.** It sits 56 px from the top, 64 px tall, with 88 px side insets
  and no background band. Left to right:
  - the Silo wordmark, 96 px wide;
  - then, centred on the screen, a 58 px Search circle, then Home, Movies,
    Series, For You, and Calendar, 8 px apart;
  - the 58 px profile avatar, at the right inset.

  The avatar, here and in its menu's header, is drawn as on the profile
  picker (section 5.4). A library tab appears only when the profile can see a
  library of that type; For You and Calendar always appear. The bar is fixed
  and matches tvOS and Android TV, which also show Music and Audiobooks
  tabs that Roku defers. Requests is in the avatar menu (section 5.11).
  Opening any of them from the bar starts in its content. The bar appears on root pages only: Search is a pushed
  page without it (D3), and detail pages have none.
- **Tabs** are capsules 56 px tall with 29 px side padding and 26 px labels:
  - focused: a pure white fill with black text;
  - selected: a white 14% fill with a white 10% border;
  - resting: no fill, with labels white at 62%.

  The Search circle follows the same states. The avatar has no ring at rest;
  focused, it gets a 3 px white ring inside the circle and grows to 60 px. The
  bar dims to 70% over 0.2 s while focus is in the content.
- **Panels.** Resting 250 ms on Movies, Series, For You, Live TV, or the avatar
  opens a preview with no row highlighted. Down enters the panel. OK on
  the avatar also enters its menu. Moving to another bar item closes the
  preview. Panels are drawn
  as gradients from `#23252C` at 92% to `#141519` at 95% with a 1 px border
  from white 22% to 5%, radius 22 (the library flyout 18).
- **Avatar menu.**
  - Panel: 460 px wide, top at 132, right edge at the right inset, padding 14.
  - Header: a 44 px avatar; the profile's name in 24 px SemiBold; the
    server's display name in uppercase, 14 px, letter-spaced, at 38%.
  - Rows: History, Requests (while the server offers Requests, section
    5.11), and Watch Party ("Return to Watch Party" in a party, while the
    server offers one: [`watch-party.md`](watch-party.md) section 4.1); then
    Settings, the profile row, Change Account (section 7.5) directly under
    it, and Sign Out, the same order on tvOS and Android TV. Watchlist and
    Favorites are in the For You menu only. They are 54 px tall (22 px
    SemiBold, 16 px inset), 10 px apart. A focused row gets a white fill with
    radius 14; resting labels are at 86%, and Sign Out is red at 90%. The
    menu opens on its first row, History.
  - The profile row follows the open account's profile list as the client
    last read it, without a restart:
    - Switch Profile while the list has two or more profiles, and before
      any list is known. It opens the account's picker, which stays open.
    - Add Profile while the list has one profile and the account may have
      more: the profile list's `max_profiles` is above 1, or the server did
      not send it. It opens New Profile (section 5.4) without the picker,
      after the primary profile's PIN when it has one. Once the profile is
      created, or may have been, the account's picker shows, as after Add
      profile on the picker; Cancel and Back return to the page the menu
      was on.
    - No row while the list has one profile and `max_profiles` is 1: there
      is nothing to switch to or add, and Change Account follows Settings.

    The limit is saved with the account's profile list (section 7.5), so
    the row is right as soon as the app starts, and after a restart an
    account limited to one profile never offers Add Profile. Each page
    with the bar reads the list again as it starts, as the launch's profile
    step does without drawing the picker, so a profile added or removed
    elsewhere, or a changed limit, shows without the picker; a menu already
    open when the answer arrives is built again, keeping its highlighted
    row. When several reads of the list are in flight, the answer to the
    one sent last stands. The limit is unknown only for a server that does
    not send it, or before any list was read.
  - Change Account always shows; accounts and servers are added there. The
    menu is the Roku's own account's: a phone's profile handoff
    ([`silocontrol.md`](silocontrol.md) section 8) borrows an identity for
    playback only and changes no row.
  - A divider separates groups only.
  - Sign Out asks for confirmation (Cancel / Sign Out), saying the server
    is removed too when it has no other account (section 7.5).
- **For You menu** (tvOS's `TVForYouDropdown`). The avatar menu's panel,
  460 px wide at y 132, centred under the tab within the side insets,
  headed "FOR YOU" in the library list's header style, then
  Recommendations, Watchlist, and Favorites as the avatar menu's rows, each after a
  26 px glyph (bookmark, heart, sparkles) in a 30 px column, 14 px before
  its label. Watchlist and Favorites show only when
  `GET /api/v2/capabilities/personal-lists` answers `state` `available`
  and `allowed` true for the profile. Each page with the bar reads it as
  it starts; a failed read or an older server without the document leaves
  them out. Entering it highlights its first row; Up past the first row closes
  it onto the tab, and Down past the last closes it into the content.
  Watchlist and Favorites open their pages;
  Recommendations opens the For You page, or on that page enters its
  content.
- **Library list** (Movies or Series).
  - Level 1: a 460 px column at y 132, centred under the tab and kept within
    88–1832 together with its flyout. Padding 14. Header ("MOVIE LIBRARIES"):
    14 px, letter-spaced, 38%. Library rows: 58 px (22 px SemiBold, 18 px
    padding), no spacing, radius 14. At most 6 rows show before the list
    scrolls.
  - Level 2: a 300 px flyout, 18 px to the right. Padding 10. Section rows
    Recommended and Browse: 50 px (20 px SemiBold), radius 12.
  - The flyout follows the highlighted library after it rests 150 ms, or at
    once on Right. Its first section row is centred on that library's row.
  - Up past the first row closes the list onto the tab. Down past the last
    row closes it and enters the content.
  - There is no hint line.
- **Moving between the bar and the content.** Down from Home's tab, or from
  the bar on Home, goes to the first row's first card and scrolls to the top.
  Up from the first content row moves focus to the selected tab.
- **Back** closes an open list or overlay first. From content on a tab page, it
  moves focus to the selected tab. On the bar it goes to the Home tab; on
  Home's tab it exits the app. On a pushed screen it returns to the previous
  screen.
- **Row scrolling.** Rows scroll as the focus moves, as on tvOS: focus moves
  along a row until it nears the screen's edge, then the row scrolls.
- On return to a screen, focus goes back to the same item in the same row.
  If the item is gone, focus goes to the same position, then the nearest row.
  When the target is on a page that hasn't loaded yet, focus waits for it.
  The item is the card focused when the screen was covered, found by its ID
  wherever its row now puts it, including when the row loads again after the
  return (Continue Watching puts the title just played first). As on tvOS and
  Android TV, neither the item a player played nor its series is used, and an
  item is not followed into another row. A move the viewer makes while focus
  is still waiting or on its way back wins: the restoration is dropped, so
  it never takes focus back from the card the viewer chose. Where new rows
  or items put the list's own ring (their first card, or the place it had,
  which run 14's TV kept after a quiet refresh) is not a move, so a viewer
  who lands on one of those places in the 50 to 150 ms before the jump
  takes still sees focus restored.

### 5.4 Setup, sign-in, and profiles

- **First-run layout.**
  - Background: the brand mesh (`#0034FB`, `#F50B4F`, `#FD7403`) over black,
    darkened on the left, as a packaged image.
  - Frame: padding 90 px at the sides and 60 px at the top. A 64 px top row
    holds the Silo wordmark, drawn 122×64 4 px in from the column as tvOS's
    150 pt `SiloWordmarkView` draws its letters, on the left; on the server screen it
    also holds a chip with the TV's name on the right.
  - Below the top row: a 900 px column on the left and a 640 px card on the
    right (radius 40, `#1F1F1F` at 72%, 1 px white 14% outline), 80 px apart.
    They are centred in the space below the top row (centre y 572).
  - The column holds the whole form (D6). The card holds tvOS's "Type on
    your phone" (a phone in a 112 px glass circle), with Roku's way of
    typing on a phone: the Roku mobile app's keyboard. The phone-first
    setup screen puts the setup steps there, the code sign-in its QR code,
    and the Companion screen a card for each stage. Message screens have no
    card.
  - Type: headlines 88 px Heavy, two or three lines, their lines about
    105 px apart as tvOS sets them. Body 28 px Regular at 62%, 22 px below
    the headline.
  - Status chips (tvOS's `MarqueeTVStatusChip`): 52 px capsules, white 8%
    under a white 14% outline, 22 px Medium text at 62% after a small
    spinner or glyph. One sits over a headline where tvOS has one ("Looking
    for a phone or tablet…", the Companion screen's stages).
  - Glyphs: fields and buttons carry tvOS's symbols (globe, person, lock,
    eye, key, QR code, gear), drawn as packaged white line art.
  - Fields: 760×84, radius 16, text 30 px with a 30 px inset. At rest, a white
    8% fill with a 1 px white 12% outline. Focused, a `#EDEDED` fill with
    black text, scaled 1.04. In error, a 3 px `#FF6961` outline at 75%.
  - Errors: 24 px `#FF6961`, directly under their field.
  - Buttons: 76 px tall, labels 29 px SemiBold, 40 px side padding, sized to
    their labels, in one row 22 px apart.
    - Primary: a white 8% fill with a white 14% outline.
    - Plain (Back, Change server, Cancel): no capsule at rest, labels at 62%.
    - Focused: an `#EDEDED` fill with black text, scaled 1.06.
- **Server address.** Server setup opens directly on on-device address entry
  while the Roku continues to advertise `_silopair-roku._tcp` in the
  background so a phone on the same Wi‑Fi can still discover and set up the
  TV ([`companion-pairing.md`](companion-pairing.md)). Above the address field,
  up to two verified Silo servers discovered on the local network
  (`_silo._tcp.local`, verified via `GET /api/v2/system/identity` and text-only
  `GET /api/v2/theme/branding`) appear as compact 80 px server cards without
  moving focus off the address field. Below the field sit Advanced options (a
  compact plain button with a gear, "Hide advanced options" while open, which
  shows the protocol Auto/HTTPS/HTTP and a 250 px Port field) and the action
  row: Connect and Try the demo on first run (signing in to the shared demo
  account on `https://demo.siloserver.org` via `POST /api/v2/auth/demo` with an
  ordinary session after strict `request_origin` verification), or Connect and
  Back when Change server pushed the screen. Pressing Back while connecting or opening the demo cancels the
  in-flight attempt. A chosen protocol replaces a typed one; a port typed in
  the address wins over the Port field. An address without a scheme tries
  HTTPS, then HTTP. Before using plain HTTP (typed or discovered on LAN), the
  client asks "Connect without encryption?", and for discovered LAN servers
  also confirms `server_id` matches before saving the origin. The address
  keyboard keeps its `https://`, `http://`, and `.com` chips (5.9).
- **Saved servers.** Change server (sign-in and the message screens; the
  picker, Settings, and the avatar menu reach servers through Change
  Account, section 7.5) opens this list
  when another server is saved, and server setup ("Set up with your phone")
  otherwise. Message
  screen layout with no card: "Choose a server", "Switch to a saved server,
  or add another.", then one row per server, then Add server and Back.
  - Rows: the server card at 760 px, its badge at the right edge: CURRENT
    for the server in use, first; then the others, most recently used first,
    SIGNED OUT on one without a kept session. The name is the server's own
    (theme/branding's `server_name`, read once for a server without one),
    else its host. Rows are 16 px apart, four at a time; more scroll.
  - Focus starts on the current server. A focused row is `#EDEDED` with
    black text, scaled 1.03. A compact plain Remove sits 22 px right of each
    row; Options (*) on a row removes it too.
  - OK on the current server goes back. On another, its row says
    CONNECTING… while `system/info` checks it as address entry checks a
    typed address; the app then starts over on that server
    with the sign-in it kept, so its remembered profile reopens. A server
    that does not answer shows "Couldn't reach {server}…" under the list;
    one too old shows "Server update required".
  - Remove asks "Remove {server}?" (Remove / Cancel). Removing the current
    server signs it out and switches to the most recently used saved
    server, which the dialog names, or to address entry when none is left.
- **Sign-in.** On-device password sign-in leads whenever the server accepts
  passwords, while the device-code loop runs in the background when the server
  offers code sign-in so companion phone pairing and "Use your phone instead"
  stay immediately ready:
  - A server card sits above the headline: an 80 px mark (the server's
    initial), the server's own name (theme/branding's `server_name`, read
    as the screen opens; its host until then) in 34 px Bold, its host in
    23 px at 40%, and a "SECURE" (lock) or "HTTP" (open lock) badge.
    Padding 24, radius 30.
  - Password form (default when `password_login` is offered): "Sign in with a
    password"; "Use your {server} username and password." (or "This server
    only supports password sign-in." without codes); Username (person), then
    Password (lock) with a 76 px eye button beside it (eye with a slash while
    shown), then the error line, then Sign in, Use your phone instead (QR
    code; switches to the code view when offered), and Change server.
  - Code view (reached via "Use your phone instead", or directly when the
    server disables passwords while offering codes): "Sign in to {server}";
    "Scan the code with your phone's camera, or go to {host}/activate and
    enter it. Approve on your phone and this Roku signs in by itself."; the
    nearby hint (a phone glyph, "Have Silo on your phone? Open it on the same
    Wi‑Fi to sign in this TV.", 22 px at 40%); then the state's action (Try
    again, or Show a new code), Sign in with a password (key; when the server
    takes passwords), and Change server. Back from the code view returns to
    the password form without stopping the background code loop. The card
    holds the QR code (360 px on a white frame, radius 24, 30 px margin), the
    code grouped 4+4 in 72 px, `{host}/activate` in 24 px, and the status
    line with a small spinner ("Waiting for approval", "Continue on your
    phone", "Signed in as {account}", …); a state that ended shows a symbol
    in place of the QR code. Section 7.2 runs the code.
  - A declined or paused code has none on screen, so the lead reads "Show a
    new code to try again, or sign in with a password." ("Show a new code to
    try again." when the server takes no passwords). A declined code's
    status is "Sign-in was declined." (the TV cannot tell a phone's decline
    from a browser's); a paused one keeps "Sign-in paused."
    With Show a new code, Sign in with a password, and Change server in one
    row, the row is drawn in the compact button size when it would reach
    the card, so a focused Change server stays clear of it (a Roku fit
    adjustment: tvOS cuts the labels off instead).
  - A failure shows "Incorrect username or password." (tvOS's wording).
- **Server not ready.** When `GET /api/v2/system/setup` reports
  `needs_setup`, sign-in becomes tvOS's message screen: the server card with
  a "SETUP NEEDED" badge in the warning colour, "This server isn't ready",
  "Ask the server administrator to finish setup. When it is ready, check
  again.", then Check again and Change server. Check again reads the setup
  status once more ("Checking…" meanwhile): a server now set up goes on to
  sign-in; otherwise "This server still needs administrator setup." or
  "Couldn't reach the server. Check it's running and try again." shows 20 px
  under the body. The client offers no setup itself (section 3.4).
- **Profile picker.**
  - Heading: "Who's watching?" in 64 px Heavy; "Signed in as {username}" in
    28 px at 62%, 14 px below.
  - Grid, 84 px below: 220 px round avatars in 240 px columns 44 px apart, up
    to six per row, rows 60 px apart, centred.
  - Names: 30 px SemiBold, at 62% at rest and 100% when focused. They sit
    26 px below the avatar at rest and 44 px when focused.
  - Focused avatar: scale 1.12 with a 6 px `#EDEDED` ring 12 px outside it.
  - A profile without an image shows its initial on its colour.
  - Badges: PIN profiles carry a lock badge. Child profiles carry a KIDS badge
    (a white capsule with black text, top right).
  - Change server and Sign out, compact buttons 20 px apart, are pinned 60 px
    above the bottom edge, centred. The heading and grid are centred in the
    space above them. Sign out asks for confirmation (Cancel / Sign out),
    as the avatar menu's does.
  - A list that fails to load shows the error as section 5.8 does, with Try
    again.
  - Focus starts on the profile last opened on this device, else the first.
  - Add profile, tvOS's last tile, follows the profiles when the household
    has a primary profile (the one marked `is_primary`, or an only profile),
    as Android TV shows it: a 220 px circle with a 2 px dashed outline at
    25% and a 66 px plus at 40%, the name "Add profile"; focused, the circle
    fills white at 14%, the outline goes to 70%, the plus to 100%, and it
    takes the profiles' ring, scale, and name. It opens the primary
    profile's PIN when it has one, then New Profile; back on the picker, the
    list is read again and a new profile joins it with focus.
  - An account with a single profile and no PIN skips the picker, whatever
    Profile Selection says, unless the viewer chose Switch Profile (section
    7.5).
- **Profile at launch.** Whether a launch reopens the profile last chosen on
  this device or asks "Who's watching?" follows Profile Selection (Settings
  > General, section 5.8.1), as tvOS's `ProfileLaunchPreferences` and
  Android TV's decide it:
  - Automatic reopens it; a PIN-locked profile reopens with the token this
    device keeps for it, without asking for the PIN.
  - Every Time shows the picker at every launch, after every sign-in, and
    after a change of server.
  - After 1 Hour and After 12 Hours show it once Silo has been away that
    long (below), or when the TV's clock reads earlier than Silo's last use.
  - Whenever the picker is shown this way, focus starts on the remembered
    profile, and the device forgets its profile tokens, so a PIN-locked
    profile asks for its PIN again.
  - With two or more saved accounts on this Roku, a launch that asks this
    way, and a return from sleep that does (below), show Change Account in
    the picker's place, so the viewer says whose account before a profile
    opens (section 7.5). With one saved account nothing changes, and
    Automatic reopens the last account and profile however many are saved.
  - A new TV starts on Every Time. The first profile opened from the picker
    on it is offered as tvOS offers it: one the viewer picks, on the picker
    or with its PIN (a child profile too), or the account's only profile
    when the picker skips itself after a sign-in (tvOS's
    `skipPickerIfSingleProfile` goes through the same selection). The
    offer reads "Open {name} automatically?", "Silo can skip Who's Watching
    and open this profile when it starts on this Roku. You can change this
    later in Settings > General > Profile Selection.", with
    Remember (Profile Selection becomes Automatic) and Ask Every Time (it
    stays Every Time). Back answers Ask Every Time, as Menu does on tvOS.
    Choosing in Settings answers the offer too. A TV that already
    remembered a profile before this setting starts on Automatic, with no
    offer.
  - The offer is a dialog over the first screen after the picker, shown
    once that screen has rendered (5.9). A profile a deep link opens is
    never offered.
  - Time away is time since Silo was last in use on this device with a
    profile open (assumption AG-572). A Roku app is closed when the viewer
    leaves it, so a launch measures from the last use the app stamped: at
    each choice of profile and, under a timed choice, every five minutes
    while a profile is open. A Roku that sleeps with Silo still open (a
    player's suspend) counts as away from the last moment before the
    sleep: on waking, Every Time asks at once and a timed choice asks when
    the sleep ran past it, after closing the player.
- **PIN.**
  - Full screen, over the mesh darkened by black 35%.
  - One centred column: the profile avatar (160 px); the name in 38 px Bold,
    14 px below; four 26 px dots 28 px apart, 34 px below the name; one
    status line 18 px under the dots; the PIN pad, 30 px below; Cancel (a
    compact plain button), 30 px below that.
  - Dots: an empty dot is a ring at 70%.
  - Status line: 34 px tall, 26 px text, reading "Enter your PIN" at 62%,
    "Checking…", or the error in `#FF6961` (a lockout gives the minutes left).
  - The PIN submits on the fourth digit. A wrong PIN turns the dots red. Back
    deletes the last digit, then cancels.
  - For Add profile, the screen takes the primary profile's PIN the same
    way; it chooses no profile, and gives way to New Profile.
- **New Profile** (tvOS's `CreateProfileView`).
  - Full screen on black. "New Profile" in 48 px SemiBold and "Give it a
    name." in 20 px at 55%, 4 px below, 60 px from the top and 80 px from
    the left; Cancel, a compact button, at the right.
  - 32 px below, the preview column, 360 px wide: the picker's tile at rest
    with the typed name (or "Your Name") and the chosen picture or initial.
    PIN and Child Profile add the lock and KIDS badges. Until a name is
    entered, "Your tile will look like this." appears 24 px below it.
  - 80 px to its right, the form, which scrolls to keep the highlighted
    control 60 px inside the screen. Sections 32 px apart, each under an
    uppercase caption (19 px SemiBold, letter-spaced, 50%), 10 px above it:
    - Avatar appears when the profile list reports `farm_avatars_supported: true`.
      If that request fails, Try again reloads the list without clearing
      the form. A successful response without the flag hides the row.
      New Profile requests `GET /api/v2/profiles/avatar-catalog` with account
      authentication and the applied language tag in `locale`. It displays
      categories and pictures in server order with the labels the server
      supplies. An unavailable, empty or malformed catalog falls back to the
      original 40 presets. Pictures load from the current server through each
      preset's signed `image_url`. A server without it, and the original 40,
      use the deprecated `/profile-avatars/farm-<id>.png`. Both resolve under
      the server's base path.
      Choose a category with OK, then move down to the pictures. OK previews
      a picture and marks it with a check. OK again clears it. Changing
      categories keeps the selection.
      A selection sends `avatar: "preset:farm-<id>"` when creating the profile.
      Otherwise the request omits `avatar`.
    - Name: a first-run field, "Profile name", typed with the Roku keyboard,
      at most 64 characters;
    - PIN (optional): a field, "4-digit PIN", typed with the keyboard's
      digits; a partial PIN shows "Enter all 4 digits, or clear the field
      for no PIN." 10 px under it;
    - Child Profile, "Restricts content to kid-friendly ratings": a switch
      row (20 px Medium title, 16 px detail at 55%, a 58 px switch, white
      with a dark puck when on); highlighted, it fills white at 8% with a
      white 35% outline;
    - for a child, a panel (radius 16, 14 px inside, rows 14 px apart):
      Maximum content rating, whose OK opens Settings' centred menu with
      G / TV-G, PG / TV-PG / TV-Y7 (the default), PG-13 / TV-14, and R /
      TV-MA / NC-17; Restrict libraries, on by default; and, while it is on,
      "Allowed libraries" with a switch for each of the account's libraries,
      or "Loading libraries…", "Couldn't load libraries." with Try again, or
      "No libraries are available to assign.";
    - Create Profile, a first-run button, 40 px below.
  - Create Profile with no name, a partial PIN, or a restricted child profile
    without a library shows tvOS's alert (Name Required, PIN Too Short,
    Choose a Library) and highlights what is missing. Otherwise it reads
    "Creating…" and nothing else acts until the server answers. A created
    profile returns to the picker. A taken name, a full household, or
    another refusal shows "Can't Create Profile" with the server's reason;
    no answer shows "Profile May Have Been Created" and returns to the
    picker, so the list shows whether it was; a refused primary token returns
    to the picker to enter its PIN again. Opened from the avatar menu's Add
    Profile (section 5.3), no picker is beneath: each of those opens the
    account's picker in the form's place, and Cancel returns to the page
    the menu was on.
  - tvOS's "Allow requests" switch shows only on servers that accept
    `requests_allowed`; none does on silo-server `main` (f133b241f), so
    Roku leaves it out until one does.

### 5.5 Home and libraries

- **Hero.** The top of Home is display-only and shows the focused card.
  - Backdrop: 1229×756 at the top right, filling its box. It fades
    horizontally from opaque at x ≥ 1527 to clear at x 691. Vertically it is
    opaque to y 287, then 88% at 393, 58% at 514, 24% at 612, and clear at
    680.
  - A full-width 190 px scrim, from black 50% to clear, sits under the top
    bar.
  - Wash (tvOS's ambient backdrop wash, silo-apple #829): three tints from
    the shown card's picture (its `backdrop_thumbhash`, or `poster_thumbhash`
    when the poster stands in), decoded at 12×12 and sampled as tvOS's
    `HeroBackdropPalette` samples: the average (base), the strongest hue
    weighted by saturation times value squared (accent), and the darkest
    quarter (shadow), each moved to luminance 0.22, 0.22, and 0.07. Where
    cards round their own corners (Roku OS 16 `Effect`, not the low tier),
    the base at 42% over black fills the whole page; the accent glows up
    from the page's foot, an ellipse 0.3 of the page across and high
    centred at x 1344, at 30%; the shadow pools in the bottom-left corner,
    0.42 of the page across and high, at 55%. Elsewhere only the base, at
    42%, fills the hero to y 287 and fades to black at the row band
    (y 596), above the cards' painted corners. The backdrop's fades blend
    the art into the base, and the colours change with the backdrop's
    0.24 s cross-fade. Without a ThumbHash the page stays black (5.9).
  - Once focus rests on a card, the backdrops and logos of the cards on
    either side are decoded ahead at the hero's sizes (not on the low
    tier), so moving to either shows them at once.
  - Text block: 880 px wide at x 88, its bottom at y 536 (D12: from the repo's
    tvOS screenshot; check it against a tvOS frame when one can be captured),
    with 14 px between items, top to bottom:
    - the title logo, fitted within 880×200; or the title in 84 px, at most
      two lines (always the text title when the profile turns title art off,
      `ui.title_art`);
    - a 27 px meta line in 20 px Medium at 60%: the content rating as a chip,
      then year · first genre · runtime · IMDb (else TMDB) score, and on
      Continue Watching "Nm left". Episodes read "S2 E7 · title · runtime ·
      Nm left";
    - the synopsis, 22 px Regular at 60% with 6 px line spacing, 780 px wide,
      three lines (two with a logo or a wrapped title);
    - a 27 px badge line of up to three chips: resolution, Dolby Vision or HDR,
      Atmos or the audio format. Chips are 15 px SemiBold, letter-spaced, at
      92%, on a white 7% fill with a white 24% border and radius 6.
  - tvOS's line for the air date and top three cast is deferred (section 3.3).
  - Text follows focus at once. The backdrop changes after focus rests 150 ms,
    with a 0.24 s cross-fade; the first backdrop appears without a fade.
  - Description translation (tvOS's `CardDescriptionTranslation`): section
    cards carry `pending_translation_language` when their description is
    missing in the profile's metadata language. In the server's `auto`
    on-view mode, a card of a featured section (`featured`) translates once
    per item and language after focus rests on it for 1.5 s: the hero sends
    `POST /api/v2/catalog/items/{id}/translate-description` with that
    language and reads the item again on the detail page's schedule (5.6)
    until the language clears, then shows its text. Meanwhile the meta line
    leads with "Translating…" and the synopsis dims to 50%; over AI text
    (`machine_translated_fields` holds `overview`) it leads with
    "Translated by AI", on any card. Other rows, and the `button` mode,
    leave the action to the detail page, as the marquee takes no focus.
    One translation runs at a time (5.9).
  - With focus in the top bar, the hero keeps the last focused card: after
    the rows are read again, the same card wherever it moved. A new On Now
    shelf at the top of the page is the exception: the hero then shows its
    first card.
- **Rows.**
  - Band: rows appear in server order, the band's top at y 596. The focused
    row aligns to that top, so one row and the top of the next show.
  - Header: 36 px SemiBold, one line. Cards start 34 px below it, 40 px apart.
  - **On Now.** When the profile can use Live TV and `GET /api/v2/tv/capabilities`
    reports `home_rows`, Home reads `GET /api/v2/tv/home-rows` alongside the
    effective `tv.timezone` setting. Program times follow the same rules as
    Full Guide (5.12), including the device zone when the setting is at its
    default. Each row goes at the top or after the named section. A nearby row
    asks `GET /api/v2/tv/on-now` for its favorites, collection or group,
    up to the row's limit or 20 cards, whichever is smaller. OK on a playable
    channel opens it through Live TV (5.12). Explore all opens On Now with
    the same filter. Off-air scheduled cards open that list without tuning.
    Empty or failed TV rows leave the other Home sections available. A loaded
    shelf keeps its cards and keeps focus on its card while Home or the shelf
    is read again and when that read fails. After a failure it asks again
    after a minute; an ended program then shows no time left. The shelf
    disappears when the answer is empty, `403` or `404`. A shelf added above
    the first row shows as soon as it has cards while focus is in the top
    bar and the page is at its top; otherwise focus and the page stay put.
    The shelf uses the On Now card with a single line for the program
    title. The station, favorite, progress, facts and next program remain
    visible while focus moves. The Home hero shows the program rating
    and overview when available. Returning to Home updates the countdown,
    progress and spoken label from the retained slot before the refresh.
    The Home shelf title and the On Now page name the schedule zone when
    it differs from the Roku clock.
  - Card shapes: landscape cards (360×200) for On Now, Continue Watching,
    in-progress and any "next" section. Every other row shows posters, including rows of
    episodes (section 5.9).
  - Other captions sit 22 px under posters and 14 px under landscape cards. The
    title is 24 px Medium at 45%, white when focused. A second line,
    4 px below it, shows the year for movies and series, or "S01E02 · Pilot"
    beneath an episode's series name. Metadata is 20 px Regular at 32%, white
    at 92% when focused. Focus changes only the colour, so a truncated title
    does not reflow (tvOS's `tvCardTitleFocus`). Both lines stay single-line
    and truncate at the tail; where the lifted card reaches past the caption's
    gap less 8 px they drop together by the difference (2 px under Browse's
    posters, none under a row's). Rows and grids reserve space for both lines
    and the focus drop. The low tier keeps both
    lines without scaling or dropping them.
    Focus does not change caption width, horizontal position, or font size.
    The vertical drop is 5 px under row posters and 13 px under landscape
    cards, matching tvOS's fixed 19 px overhang and 8 px clearance.
    Episodes use their own title when the series name is missing, omit an
    episode title that repeats the series name, and show whichever metadata
    is available (the code requires both season and episode numbers). Missing
    years leave the second line empty. This follows Apple TV's card captions
    at `silo-apple` revision `b514800f`.
  - A watched item carries a black check on an emerald (`#00BC7D`) disc
    with a white 35% rim at the physical top right. As on Apple TV
    (`silo-apple` revision `4d3778ef`), use the artwork inside the space
    reserved for focus. Round 10% of a poster's width or 12.5% of a wide
    still's height to 24–30 px. The inset is 4.5% of the shorter edge,
    rounded to 8–12 px. A 176 px poster has a 24 px check, a 260 px poster
    has a 26 px check and a 360×200 still has a 25 px check. SceneGraph
    scales the card and its badges together from the FHD coordinates.
  - Card overlays (silo-server `docs/architecture/card-overlays.md`; the web
    client's `CardOverlays` at silo-server `ae3bac00c9`): posters, landscape
    cards, and episode stills carry the badges the profile's
    `ui.card_overlays` document picks, or the server's default from
    `GET /api/v2/settings/overlay-config`, while `ui.card_overlays_enabled`
    (else the config's `enabled`) is on. Every badge, preset (minimal,
    classic, vibrant, pill, square, plate, band), `style` override, position
    (three corners and the two edge rails), cap (three a corner, four a
    rail), shared bottom row, and uploaded image (`image`, `valueImages`,
    from `/api/v2/overlay-images/{ref}`) follows the contract and the web's
    renderer. A poster scales the web's lengths by its width over 185 px; a
    landscape card or episode still draws them at 1 and lifts its bottom row
    16 px clear of the card's foot when it has a progress bar, above the
    bar. The top left badges use the space beside the actual check or
    count, including room for shadows. Each first tries its normal size,
    then tighter horizontal padding and icon spacing, then condensed
    text. A combined format can put video above audio, or resolution above
    dynamic range if there is no audio. The icon stays on the first line.
    A rating can put its source above the full score. A band stays on one
    line and drops trailing marks that do not fit. Roku reads the document.
    The web client is its editor.
    The shell reads it again each time a page with the top bar
    starts, and a profile without an answer yet shows no badges. A failed
    read keeps what applies; a 404 (a server without the endpoint) falls
    back to the server's default, or to the built-in document. The uploaded
    images a document draws download through `ApiTask` before it applies,
    each once a session, so no card is drawn without them; one that fails
    leaves its badge as it draws without the image.
  - Card overlays draw without costing frames. `OverlayArtTask` draws each
    card's badges once per distinct look, size, and data. A card that
    rounds its corners with the 9-patch frame (no `Effect`, a 1080p UI)
    shows them in that frame: a 9-patch of its top and bottom bands, the
    badges and corners, around clear rows that stretch down the middle,
    so overlays add no node and no texture beyond the frame's. Elsewhere,
    and for badges that reach the card's middle (the edge rails), a card
    shows its top half's and bottom half's badges as up to two Posters.
    Rows ask for their cards' images as their content arrives, and the
    Task draws only while focus has rested 1.5 s, since encoding an image
    stalls the frames drawn meanwhile. A card whose image is not drawn yet,
    such as one in a row loaded as focus reaches it, shows its badges once
    focus rests. Measured against the release before card overlays,
    scrolling a Home row and moving between rows keep their frame rates on
    the Ultra 4850X (Roku OS 16.0.4, `Effect`, Posters) and the 55R625
    (15.3.4, frame) within each device's run-to-run spread; a 720p UI, which
    uses the Posters, was not measured.
  - A started, unfinished series or season poster (`user_state.watched_count`
    above 0 and `unplayed_count` above 0) shows the episodes left in the
    check's place on a black 65% capsule with a 1 px white 20% ring.
    The height is 14% of the poster width rounded to 34–40 px. The digits
    are 9% rounded to 23–26 px in Bold. The capsule widens for the full
    ungrouped count with 0.4 em on each side. The check takes precedence.
    Both appear even when metadata is off. A watch change clears the
    earlier total until a fresh read or a refusal restores it.
  - OK on any card opens the detail page; from Continue Watching, the detail
    page opens with that episode selected. A collection's card opens its
    collection's page instead (rows of collections, below).
  - Rows of collections (`section_type` `collection_posters`; silo-server
    `docs/catalog-api.md`, "Rows of collections", and the web client's
    `CollectionsRow`, silo-server #4410): the section carries `collections`
    rather than `items`, and the row shows one card per collection in the
    server's order. Each is the Collections grid's poster card (below): the
    title, and under it the item count when nonzero (`item_count`, the
    titles the viewer sees), over `poster_url`, which is the assigned poster
    or the viewer's collage; an empty one shows the poster placeholder.
    - OK opens the collection's page: a `library` card the server
      collection `id`, a `user` card the personal collection `id`. From
      Home the page lists every member the viewer sees, the titles the card
      counts, and `library_id` is passed but narrows nothing; on a library
      page, a mixed library's Movies or Series tab narrows it as the
      Collections grid does.
    - The row shows every card the server sends (at most 30) and has no
      Explore all card, so the 20-card cap below does not apply to it: it
      has no row page to open (the server answers a section page of it with
      no items), and a cut would leave its last collections out of reach.
      The client still stops at 40, the rows' memory bound.
    - The server never marks it featured. Focus on a server collection's
      card with a `backdrop_url` (silo-server #4415) shows that backdrop in
      the hero, washed from `backdrop_thumbhash`, under the collection's
      title and, as the meta line, its count; there is no synopsis, logo,
      rating, or badge. The server sends the 1280 px variant the collection
      page uses, except for a backdrop set to other artwork (such as the
      collection's poster), which has no wide variant and comes at card
      thumbnail size, as on the collection page; the hero zooms it to fill
      its box like any backdrop, so it shows softer, and without a
      `backdrop_thumbhash` the wash stays black. The card does not say
      which it is, so the client treats both alike.
      tvOS's marquee shows a collection's poster where its backdrop goes
      instead; Roku's hero draws only backdrops, so a card without one (a
      personal collection never has one, nor does a server collection
      without a backdrop, or any card from an older server) leaves the
      hero on the card it showed, as on an Explore all card. It keeps that
      card's copy as it was read until focus reaches another card the hero
      shows, even when the rows are read again meanwhile. When Home opens
      on such a row, the hero shows its first card if that has a backdrop;
      otherwise it stays empty until focus reaches a card it shows, and
      `AppLaunchComplete` does not wait for it. Options (*) on its cards
      does nothing.
    - The server leaves out collections the viewer can't see and rows left
      with none, so a row that arrives shows. The client reads no capability
      for it: a server without these rows never sends the type, and
      `GET /api/v2/home/capabilities`'s `collection_rows` matters only to
      Home row editing, which is deferred (section 3.3). The row is not
      part of the server's hide-watched or duplicate-title passes, and the
      client has neither.
    - Another profile's shared collection has no "by {name}" line under
      its title (`creator_profile_id` is unused), as the Collections grid
      has none (section 5.9).
  - Explore all (tvOS's `SectionExploreAllCard`, silo-apple `a65867ef`; Android
    TV's `TvExploreAllCard`): Home's and a library's Recommended rows show at
    most 20 cards, and a row with cards ends with an Explore all card (a row
    of collections, above, has neither the cap nor the card). Short rows keep
    it because aggregate reads drop titles shown earlier, so the row page can
    hold more, and Home layout rows keep that rule. A Continue
    Watching or Next Up row that shows its whole list has no card (owner's
    request, 2026-11-13, on every Silo client), since its page would hold
    the same cards. A row shows its whole list when its `section_type` is
    `continue_watching`, `in_progress`, or `next_up`, its `total_count` is a
    number no greater than the items the server sent (counted before the
    cut to 20), and it sent fewer items than the row's limit: 20, or the
    section's `item_limit` when that is positive and lower. A row filled to
    its limit was cut there, whatever `total_count` says, and a row without
    a `total_count` keeps the card. The card is the row's only way to its
    page; row titles take no focus. It has the row's card shape (a 176×264
    poster, or a 360×200 landscape card in a landscape row) and lifts like
    the cards beside it, on the raised surface (`#15171C`) with no artwork
    and no caption: tvOS's mark, a 30 px arrow on a 66 px white 12% disc,
    centred 18 px above "Explore all" in the focused card title style at
    `#EDEDED`.
    The audio guide says "Explore all, {row title}". Focus on it leaves the
    hero on the card it showed; Options (*) on it does nothing. OK opens the
    row's page; Back returns focus to the card, or to the row's last card
    when the row came back without one. A row loaded later (5.8) gets its
    card with its items, by the same rule. For You and the Calendar have no
    card.
  - Home layout. On first load and refresh, Home requests
    `GET /api/v2/home/layout` because the aggregate Home response can exceed
    Roku's 2 MiB decoded response budget. When
    `GET /api/v2/home/capabilities` advertises `include_items_max`, the
    layout request asks for up to four initial rows via `include_items`,
    bounded by `include_items_max`. When `include_items_max` is absent, or
    the capability read fails or takes over 3 seconds, Home requests the
    layout without included cards. If a layout response with included cards
    exceeds the 2 MiB decoded response budget or returns 422 for unknown
    `include_items` or `item_limit`, Home retries `GET /api/v2/home/layout`
    as headers only. If `GET /api/v2/home/layout` returns 404 or 405, Home
    falls back to `GET /api/v2/home/sections`. Downgrades last the session.
    - Layout headers give server order. Any row whose cards were omitted from
      the layout response, including a collection row, loads through
      `GET /api/v2/home/sections/{id}/items` as focus approaches, two rows
      ahead of the visible rows, with up to four requests in flight at once.
      Empty rows and rows the server refuses make room for later headers,
      preserving the 20-row display budget. A row whose read gets no answer
      is left out without a replacement. If no row can be read, Home shows
      the error with Retry.
    - A refresh reads the layout again. A row whose cards the layout omits
      keeps the cards it showed until its own read answers as focus
      approaches, and keeps them if that read fails. A row already left out
      stays out so focus does not move. Home reads it in the background, and
      if it has cards again, one more refresh brings it back, or a later one
      if it would push the focused row out of the 20.
  - Capabilities and short rows. `GET /api/v2/home/capabilities` is read once
    per server before the first Home or library rows and cached per server
    for the session. When `row_item_limit_max` is advertised,
    `GET /api/v2/home/layout` with cards and
    `GET /api/v2/home/sections/{id}/items` send `item_limit` of 20 (or
    `row_item_limit_max`, if lower). When
    `section_item_limit_max` is advertised, the `GET /api/v2/home/sections`
    fallback and `GET /api/v2/library/{id}/sections` send `item_limit` of 20
    (or `section_item_limit_max`, if lower). A 422 response for an unknown
    `item_limit` drops `item_limit` for that request family for the session
    and retries once.
    Individual library row requests
    (`GET /api/v2/library/{id}/sections/{section_id}/items`) never send
    `item_limit`. The client caps non-collection rows at 20 cards either way,
    and a row of collections ignores `item_limit` on the server too.
- **Row page** (tvOS's `SectionCatalogView`). Pushed from a row's Explore
  all card, without the top bar.
  - The row's title at (80, 88) in the collection page's title style, its
    count at y 184 ("1 item", "57 items") once known: the server's `total`
    when exact (not `total_exact: false`, which a row listed past 200 items
    answers), else the cards read once the whole row has been.
  - The library Browse grid from `theme.browse.GRID_TOP`: six columns of
    260×390 posters with centred captions, paged 40 at a time with the
    server's cursor and held as Browse holds its pages. The cards are the
    row's, in its order: `GET /api/v2/catalog?source=section&section_id=
    {id}&scope=home`, or `scope=library&library_id={id}` for a library's
    row. OK opens a card's detail page with the library's `library_id`
    for a library row or the library filter's ID for a filtered Home row.
    The server can then limit versions to that library. Unfiltered Home
    rows and collection rows omit the ID because their titles can span
    libraries. Options (*) opens
    its menu (section 5.6); once the server takes a change from that menu,
    the page reads the row again, which may have lost the card (a Watchlist
    row, or Continue Watching after Mark as Watched). Shown again after the
    player closes, or after a personal change elsewhere, the page reads the
    row again and returns to the card that was focused, as Home and the
    list pages do.
  - States: a spinner while the first page loads; "Nothing here yet" /
    "This row does not have any items right now." with Back; "Row
    unavailable" / "This row is no longer available." with Back when the
    server answers 404 (the row was removed or hidden, or its library is no
    longer accessible); the Browse error with Retry otherwise.
  - Requests' Discover rows open the same page with their own request (their
    "See all" card is this card with that label).
- **Library landing.**
  - A library tab opens on Recommended: the same feed as Home, built from the
    library's sections without its featured ones.
  - On a mixed library, each section shows only the tab's type.
  - Within a session, a tab reopens the sub-page it last showed.
- **Browse.**
  - Page: the Sort pill at (80, 248), Filter 16 px after it and Shuffle 16
    px after Filter (tvOS's `TVBrowseControlRow`), then the grid 32 px
    below them. The grid has six columns of 260×390 posters, 40 px apart
    across and 60 px down.
  - Captions: centred, 16 px below the poster, with the same two-line title
    and metadata treatment as Home. The vertical spacing includes both lines
    and their focus drop.
  - Focus: entering Browse focuses Sort. Down from any pill goes to the
    first poster, Up to the tab; Left and Right move along Sort, Filter,
    and Shuffle, and Right from the last goes to the alphabet rail.
  - Down from a poster with none straight below it, the row below being
    the grid's short last row, goes to that row's last poster, as tvOS's
    focus engine and Android TV's grids do. Every poster grid follows
    this (Browse, Search, collections, row pages, person pages, the
    personal lists, the party picker, and box set pages), and so does the
    profile picker before Down reaches its buttons.
  - Sort pill: "Sort · Title A–Z", 24 px Medium, padding 22. At rest, a white
    7% fill and a 9% border. Focused, an `#EDEDED` fill with black text,
    scaled 1.04.
  - Sort menu: a centred 460 px panel over black 55%. Header "SORT BY" in
    18 px SemiBold at 60%. Rows are 57 px with 26 px Regular labels. A
    focused row is `#EDEDED` with radius 12, and the current sort shows its
    direction and arrow.
  - Sort options: the web client's list, in its order and with its names:
    Title, Date Added, Release Date, Latest Episode Air Date and Latest
    Episode Added (series libraries only), Year, Content Rating, Duration,
    IMDb Rating, TMDB Rating, Resolution, Bitrate, Progress, Date Viewed,
    and Plays. Each label is the shared catalog's `catalog.sort.<key>`.
    The web's RT Critic and RT Audience sorts are left out until this
    client reads the server's ratings capability (Roku deviation, issue
    #72). The menu shows 8 rows and scrolls. Choosing the active sort again
    reverses it.
  - Filter pill: "Filter" in the Sort pill's style. While filters are set,
    their number (facets with a value; HDR and Dolby Vision count once)
    follows the label 10 px after it, 18 px Bold in a 26 px black 25%
    capsule, and the pill rests at white 14% (tvOS's selected chrome).
  - Filter panel (tvOS's `TVBrowseFilterPanel`): a centred 680×680 panel
    over black 55%, in the menus' panel art with 22 px of padding. On top
    the eyebrow (16 px SemiBold, letter-spaced, at 60%) and the title (34 px
    SemiBold), then a divider with 12 px above and below. Rows are 56 px,
    4 px apart, labels 24 px Regular 16 px in; a focused row fills
    `#EDEDED`, radius 12, with black text and marks.
    - The filter list ("FILTER BY" / "Filters"): the facets the library
      offers, in tvOS's order, each with its value ("Any", the one chosen,
      or "3 selected") at 68% and a chevron: Genre, Decade (2020s to
      1960s), Watch Status (Unwatched, In Progress, Watched, Favorited,
      Watchlist), Content Rating, Resolution, Dynamic Range (HDR, Dolby
      Vision), Studio, Network, Country, Audio Language, Subtitle Language,
      and Original Language. A facet whose values the server does not list
      is left out; until `GET /api/v2/catalog/filters?library_id={id}`
      answers, only Decade, Watch Status, and Dynamic Range show, and the
      rest join the open panel as the answer lands. Then MATCH, "All
      selected filters" and "Any selected filter" as radio rows; OPTIONS,
      "Preserve sort & filters" (a box), "Reset filters" (dimmed and passed
      over while nothing is set), and "Done".
    - OK on a facet opens its values ("FILTER" / the facet's name): "All
      filters", then "Clear <facet>" while it holds a value, then its
      values, each with a radio mark, as the server lists them. OK toggles
      a value; Watch Status holds one, the others any number. Left or Back
      return to the filter list, on that facet.
    - The panel edits a copy: Done, or Back from the filter list, sends a
      changed choice, keeping the sort and letter, and focus returns to
      Filter. Preserve takes effect at once. Reset filters clears every
      facet and Match and moves to Done.
  - Filters on the wire, as tvOS's `CatalogQueryBuilder` sends them: every
    Browse read carries `match=all` or `any`, and with a filter `groups`,
    the JSON of one group per facet, each value a rule and any of them
    matching: `genre contains`; `studio`, `network`, `country`,
    `content_rating`, `resolution`, `audio_language`, `subtitle_language`,
    and `original_language is`; each decade a `year between [start,
    start+9]` with numbers; HDR and Dolby Vision `hdr` and `dolby_vision is
    true`; a watch status one rule (`watched is false` or `true`,
    `in_progress`, `favorited`, or `in_watchlist is true`). Filters work
    with the sort and the letter.
  - Remembered, as tvOS's `BrowsePrefsStore`: the sort, the filters, and
    Match for each server, profile, and library (a mixed library's Movies
    and Series tabs apart) across launches while Preserve is on, which it
    is until the viewer turns it off for that library; off forgets them.
    The letter is not remembered. ApiTask reads and writes them, with
    their JSON (assumption AG-382); Browse's first read waits for the saved
    choice, and a sort or filter chosen before it arrives wins.
  - Shuffle pill: "Shuffle", on a movie or series library (not a mixed
    library's tab, whose shuffle would play both kinds) when
    `GET /api/v2/shuffles/capabilities` answers `available`, not refused,
    and lists `library`. OK sends `POST /api/v2/shuffles` with `{ scope: {
    kind: "library", id } }`, then plays the shuffle's first pick from its
    beginning in the player (section 5.7). While the start is out the pill
    rests at 60% and a press does nothing; a refusal shows "Couldn't
    Shuffle." with why ("Nothing here can be played." for 409, "This is no
    longer available to shuffle." for 404, else "Couldn't start the
    shuffle. Try again.") top centre for four seconds (5.9).
  - Paging: the next page loads when focus is within eight rows of the end
    (five rows while memory pressure keeps three pages, so a page read at one
    end does not drop rows the other end then reads again).
  - Alphabet rail: All, #, and A–Z, beside the grid under every sort. A chosen
    letter stays when the sort changes. The rail sits 32 px from the right
    edge:
    - resting: an 18 px strip of 10 px letters at 35%, the current letter as
      an `#EDEDED` chip;
    - focused: 96 px wide, with 38×38 letter chips 4 px apart in 15 px
      SemiBold. Lit chips are `#EDEDED` with black letters; the others are at
      60%. No panel.
- **Collections.**
  - The Movies and Series library menus offer Collections alongside
    Recommended and Browse. Each opens the selected library's ordered
    collections, including profile-visible personal collections.
  - Posters show the collection title and a nonzero item count. Missing
    artwork uses the existing poster placeholder. Relative artwork resolves
    against the API origin; failed images retain that placeholder. One
    background renewal preserves the current navigation focus.
  - The server supplies the complete collection index. Roku retains only
    lightweight card metadata and materializes a bounded grid window.
    Groups retain server order, including the ungrouped section's declared
    position; empty groups are omitted.
  - One poster grid holds every group's collections (personal and server
    ones together) in the groups' order, each collection once, from y 150
    under the bar, as the personal lists' grid: eight 176×264 posters (the
    rows' size) with the same captions and gaps;
    there is no group pill, sort, or alphabet rail. Up from the grid goes to the bar.
    Opening a collection, here or from a row of collections, shows a
    paginated poster grid in server order;
    opening a title uses the existing detail page. Back restores the
    selected collection or title. Ordinary libraries retain all visible
    collection members; only a typed mixed-library view narrows membership.
    Empty and failed reads use the
    standard empty state or Retry. The empty state's button reads "Back to
    collections" on a page opened from this grid, and "Back" on one opened
    from a row of collections, which returns to Home or Recommended.
  - Shuffle on a collection's page, as tvOS's
    `LibraryCollectionDetailView` and `CollectionDetailView` and Android
    TV's `TvLibraryCollectionDetailScreen` offer it: Browse's Shuffle pill
    at (80, 248), where Browse has Sort, between the count and the grid.
    It shows once the grid has items, when the shuffle capability lists
    the collection's kind (`library_collection` for a server collection,
    `user_collection` for a personal one), and never on a mixed library's
    Movies or Series view of a collection, since a shuffle carries no media
    type and would play both. Up from the grid's first row reaches it and
    Down returns to the grid; Back from the shuffle's player lands on it
    again. OK sends `POST /api/v2/shuffles` with `{ scope: { kind, id } }`
    (the collection's ID) and plays the first pick as Browse's pill does,
    with the same 60% while it starts and the same notices for 409 and
    404. The server draws from the collection's visible movies, every
    episode of its series, and any episodes it holds, so a mixed
    collection shuffles movies and episodes together; Up Next, Pick
    Another, and Stop shuffling work as for any shuffle (section 5.7),
    with the collection's title as the scope.
  - These pages are read-only. Creating, editing, and deleting collections
    remain deferred.
- **Watchlist, Favorites, and History.** The avatar menu's rows, and For
  You's, push one page each, without the top bar (5.9).
  - The list's name ("Watchlist", "Favorites", "History") in 64 px Bold at
    (80, 48), as tvOS's `WatchlistView` titles it; History adds a count of
    the items read so far at y 132, "40+ items" while more remain and "523
    items" or "1 item" once the end is read, as tvOS counts it.
  - From y 184, tvOS's grid of eight 176×264 posters, 40 px apart across
    and 48 px down with their captions (titles 20 px over 18 px metadata,
    12 px below the poster), the top half of a third row showing, newest first: the list's
    own endpoint (`/api/v2/watchlist`, `/api/v2/favorites`,
    `/api/v2/history`), 40 a page, held and paged as Browse is. History
    lists one card per title, a series for its episodes' watches.
  - OK on a card opens its detail page. Options (*) on a card opens a
    one-row menu under the card's title: Remove from Watchlist, Remove from
    Favorites, or Remove from History (5.9). OK sends the removal, and the
    card leaves the grid once the server agrees, the cards after it moving
    up; when the grid no longer holds the card (it is reading the list
    again after a change elsewhere, a read that may predate the removal),
    the page reads the list again instead. A refusal keeps the card and
    shows the failure notice (section 5.6).
  - Empty: "Watchlist is empty" / "Add titles from a detail page and they
    will appear here."; "No favorites" / "Add favorites from a detail page
    and they will appear here."; "No watch history" / "Items you watch will
    appear here", each with a Back button. A failed first read shows the
    Browse error with Retry.
  - After a personal change anywhere in the app (a detail page's toggle,
    including one that lands after its page closed), the page reads its
    list again and returns focus to the card it was on: at once while it
    shows, else when shown again. It also reads again when shown after the
    player closes, since playback moves History's order and a card's
    progress.
- **Empty states.**
  - Home: "Nothing to watch yet" / "Add media to your libraries or start
    watching to see it here."
  - Library: "{Library} is empty" / "Add media to this library on the server
    to see it here."
  - Browse: "This library is empty" / "There is nothing in this library yet."
  - Browse with filters or a letter that match nothing: the page first reads
    one unfiltered item of the library (`limit=1`, `skip_total=true`, the
    tab's type; tvOS's `BrowseEmptyReason`), the spinner showing meanwhile.
    With none it says "This library is empty"; else, or when that read
    fails, "No titles match your filters", with Clear filters, which clears
    every filter and the letter, keeps the sort, and focuses Sort.

### 5.6 Search and detail

- **Search.**
  - The Search circle in the top bar opens Search as a pushed page without the
    bar (D3). The keyboard sits in a column on the left, from x 80, and the
    results in a 1080 px column on the right, from x 760; both start at
    y 232 (5.9).
  - Once a query exists, a 760 px segmented control (All, Movies, Series)
    appears at the top of the results column (D7).
  - 48 px below it, "N results" in 22 px Regular at 60%. 48 px below that, a
    grid of four 240×360 posters across, 40 px across and 60 px down.
  - Queries run 300 ms after typing stops, with 40 results per page (5.9) and
    at most 200 characters. Choosing a segment runs the query again at once.
  - Copy: before a query, "Search Silo" / "Find movies and series"; with no
    matches, "No results" / "Try a different search term".
  - Right from the keyboard's right edge moves to the results, or to the
    filter when there are none to focus; Left from the results' first column or
    the filter's first segment returns to the keyboard. Focus on results
    that come back empty moves to the keyboard, and on a failed search to
    Retry. Back from the results returns to the keyboard; the next Back
    leaves Search.
  - Captions use Browse's two-line treatment: title and year, or series
    name and "S01E02 · Pilot" for episodes. Both lines truncate at the tail.
  - An episode result opens its series' page with that episode selected.
  - Box sets (tvOS's `SearchView.boxSetSection`). When the search
    capability says `box_sets`, All and Movies (never Series or Request)
    also send `GET /api/v2/catalog/box-sets?q=&limit=4` with each query,
    cancelled by the next. Matches lead the results: 48 px under the
    filter, "Box Sets" in the section header style, 34 px down one row of
    the grid's 240×360 posters, then 48 px to the count and the titles. A
    box set card shows the collection's poster with BOX SET at its top left
    and the film count ("8 films") at its bottom right, in the calendar
    card's pills, and under it the title and "5 / 8 watched" once a film is
    played, else the years ("2001 – 2011"), else the film count. A failed
    read shows no box sets. With box sets and no titles, the box sets are
    the results and "No results" does not show.
  - Right from the keyboard and Down from the filter reach the box sets
    first; Down from them enters the titles, and while focus is in the
    titles the box sets make way, so the count and grid sit where they do
    without them; Up from the grid's first row brings them back. OK on a
    box set opens its page; a box set card has no card menu (5.9).
- **Box set page** (tvOS's `BoxSetDetailView`), pushed from a Search box
  set card or a movie page's Explore all.
  - `GET /api/v2/catalog/box-sets/{id}?library_id=` with Home's artwork
    widths: the movies TMDB lists in one collection that the viewer can see
    in that library, in release order. The card's title, backdrop, and
    overview paint the hero until it answers.
  - The detail hero, without a logo: the box set's title, then BOX SET in
    the rating chip followed by the film count, the years, and "5 of 8
    watched" once one is played, then the overview. One Play pill: "Play
    <film>", or "Continue · <film>" once some but not all are watched, for
    the first film the profile has not played (the first once all are),
    which starts where its watch state says.
  - 690 px down, "Movies" and the films in Browse's grid of six 260×390
    posters across. Focus opens on Play; Down enters the grid and the page
    moves up so the grid sits at Browse's y 332; Up from its first row
    returns. OK on a film opens its page in the box set's library;
    Options opens its card menu.
  - The page reads the box set again whenever it shows again (back from a
    film or the player), keeping it on a failed read; a 404 (box sets
    turned off for the library, or too few of its films visible) replaces
    it with "This box set isn't available" / "Box sets may be turned off
    for this library, or too few of its movies are here." and Back. A
    first read that fails offers Retry.
- **Detail hero.**
  - Frame: 690 px tall, 100 px side inset, text starting 116 px from the top
    in a 1080 px column. The backdrop, its fades, and its wash are the Home
    hero's (5.5). The ambient wash stays fixed behind the page as it
    scrolls; without it the wash reaches black at the hero's foot, y 690,
    above the first content below the action row. The logo decodes at
    Home's size, so a page opened from Home reuses the hero's bitmap.
  - Title: the logo, fitted within 650×160 (small logos are enlarged), or the
    title in uppercase, split at ": ", " — ", " – ", or " - " into a main line
    and a 40 px subtitle. The text title shows when the profile turns title
    art off (`ui.title_art`).
  - Below it, 14 px apart:
    - the metadata line, as tvOS's `factsRow` sets it: the content rating
      in Home's hero chip (5.5), then 14 px apart with a white 45% "·"
      between each two, in 24 px Medium at 88%: year (an episode's air
      date) · runtime or "N Seasons" · external ratings (the server's
      `ratings`: IMDb, RT, TMDB, as text) · first two genres ("Season N ·
      Episode M" on an episode). The genres give way first, ending in an
      ellipsis; a rating that still does not fit drops from the end;
    - the synopsis, 26 px Regular at 92%, three lines, 4 px line spacing (an
      episode's reads "Title · overview");
    - the credit line, 23 px Regular at 70%: "Directed by A, B" (movies, up
      to two directors) or "Starring A, B, C" (series, the first three cast);
    - the playback readout (below).
  - Action row: 20 px under the readout on a movie. On a series, the text sits
    in a fixed 435 px block, so the row stays at y 557.
- **Action row.** Play, or "Resume 1:02:03" ("Resume 12:34" under an hour), or
  for a series "Play S2:E3" or "Resume S1:E3", then Start Over when a resume
  point exists, then Version, Audio, and Subtitles, then Watchlist
  and More once the item is read. Resume appears
  once the saved position passes 30 seconds and is more than 5 seconds from
  the end, whether or not the server counts the item played: the server
  zeroes the position when it marks an item played and keeps it played
  through a rewatch, so a played item with a position is a rewatch stopped
  partway, which both existing apps resume.
  - Play is a 340×76 pill on movies and series, its glyph and 29 px label
    always shown, its content centred, so the buttons after it keep their
    places as the active episode changes its label. At rest it is white 10%
    with white content; focused, a white fill with black content.
  - The other buttons are 76 px circles: white 10% at rest, no ring. Focused,
    they fill white and widen to show their 26 px label. Buttons are 18 px
    apart. On the normal tier, focusing a circle animates its width and
    neighboring button positions over 280 ms with cubic ease-in/out,
    approximating tvOS’s smooth curve with Roku’s native interpolator. Its
    label fades in over 180 ms after a 60 ms delay, and fades out over 80 ms.
    Rapid focus changes retarget from the current geometry. The low tier
    snaps to the same layout. A selector stays expanded while its menu is
    open, and the menu follows the button during expansion.
  - Focus starts on Play; Left and Right move along the row. Play and Resume
    start where the watch state says (section 5.7); Start Over starts at 0.
- **Watchlist and More.** As tvOS's `TVDetailActionRow` ends a movie or
  series row. A series with nothing to play keeps the two.
  - Watchlist is a circle with a bookmark, filled while the item is on the
    list, labelled "Watchlist" when focused; the audio guide says "Add to
    watchlist" or "Remove from watchlist". OK changes it at once and sends
    `PUT` or `DELETE /api/v2/watchlist/{id}`. It shows only when the server
    offers the lists (section 5.3).
  - More is a circle with three dots. OK opens its menu, the Version
    menu's popover with the title "MORE" and no check marks: on a series
    first "Shuffle Season 2" or "Shuffle Specials" for the season shown
    (when at least two episodes have a file and the shuffle capability
    lists `season`) and "Shuffle Series" (when its seasons
    count more than one episode and the capability lists `series`), as
    tvOS's
    `TVSeriesDetailView` leads with them; then on a series whose hero
    describes an episode "Show Series Info", which puts the series back in
    the hero and Play and the rail's active card on the shown season's
    suggested episode, as tvOS's does (the season stays selected); focus
    landing on the rail's active card describes it again; then Add to
    Favorites or Remove
    from Favorites (only when the server offers the lists), then on a
    movie Mark as Watched or Mark as Unwatched; on a series Mark Series
    Watched or Unwatched, Mark Season Watched or Unwatched for the season
    shown, and Mark Episode Watched or Unwatched for the episode Play plays
    (5.9); last, Translate Description, while the page offers it
    (Description translation, below). The menu holds nothing else (5.9).
    Each row does what it said when the menu opened, even if a read that
    lands while it is open, such as the seasons read after a mark, turns
    the state it names; Shuffle <season> shuffles the season it named.
  - A Shuffle row starts a shuffle of the season (its content ID) or the
    series as Browse's Shuffle pill does (section 5.5): one start at a
    time, the first pick from its beginning, a refusal as a notice. The
    page reads the shuffle capability when it opens unless a page before
    it this session already did.
  - The flags come from the item's `user_state` (`in_watchlist`,
    `is_favorite`) and watched state (`user_data.played`, a season's counts
    of unplayed and watched episodes, an episode card's `played`). A change
    shows at once and sends `PUT`/`DELETE /api/v2/favorites/{id}` or
    `POST`/`DELETE /api/v2/watched/{id}`; the writes for one item and list
    go one at a time, the latest replacing one still waiting.
  - Once the last write for a watched change lands, the page reads the
    touched episodes again (a series' loaded seasons, else the season) for
    their check marks; on a series its seasons, for each season's counts
    and whether the series counts as watched (every season with episodes
    watched, as tvOS's `refreshWatchedSeason`), which More's Mark Season
    and Mark Series rows follow; and the action row's target for Play or
    Resume, since the server clears a resume point it marks. A series page
    also reads its seasons again when the player closes over it, with the
    watch state. A read that lands while a write is still out keeps what
    the page shows for what that write covers: a movie's watched flag, an
    episode card's flag under a mark for the episode, its season, or the
    series, a season's counts under one for the season or the series. Of
    two reads of the same thing (a watch state, a season's episodes, the
    series' seasons), one that lands after a newer one is dropped, and a
    first read of the seasons or of a season's episodes that left before a
    watched change landed is read again.
  - A refused change goes back to what the server last confirmed for it,
    once no newer write for it is out, and the page reads again what it
    covers when an earlier write was applied or a read was held back for
    it. "Couldn't update item. Your change wasn't saved." shows top centre
    over every screen for four seconds, drawn as a phone's connection
    notice is (5.9).
  - A write outlives its page: Back can take the page before the answer.
    The scene hears every write land, so an applied one still makes the
    list pages read again and a refused one still shows the notice. A page
    open on the same item, such as the item opened again before the write
    landed, shows a Watchlist or Favorites change as applied, unless a
    write of its own for it is out, and reads again what a watched change
    moves. While its own write is out, the other page's applied change
    becomes what a refusal of that write puts back.
- **Description translation.** As tvOS's
  `ItemDetailViewModel+DescriptionTranslation` and
  `DescriptionTranslationCoordinator`, gated on
  `GET /api/v2/capabilities/metadata-ai` (`state` `available` and
  `allowed`; its `on_view` mode `off`, `button`, or `auto`, anything else
  read as `off`), read once per server and profile in a session by Home,
  the detail page, or Settings, whichever opens first.
  - A page can miss up to two translations in the profile's metadata
    language: its own description (the item's
    `pending_translation_language`) and, on a series, the season shown's
    episode descriptions (any of its episode rows'
    `pending_translation_language`), which the season's job translates
    together.
  - In `auto` mode each starts once per item and language while the page
    shows. In `button` mode, and after a run fails in `auto`, More offers
    Translate Description, which starts every missing one. Neither shows
    while a run is under way, or when the server answers `off`.
  - A run sends `POST /api/v2/catalog/items/{id}/translate-description`
    (the item's or the season's content ID) with
    `{ "target_language": <the reported language> }`. The server has no job
    read for viewers, so the page reads the item, or the season's episodes,
    again after 1, 2, 2, 3, 3, 4, 5, 5, 5, 5, 5, and 5 seconds until the
    language no longer shows, and puts the new overview, tagline, and AI
    mark on the page. After 45 s, or a 202 job already `failed` or
    `canceled`, the run fails. A refused request (422 when nothing is left
    to translate, 429 when rate limited) is read once and ends well if the
    text is there.
  - The hero says what happens under the synopsis, 6 px below it in 22 px
    Regular at 70%, taking its line from the synopsis: "Translating…" with
    the synopsis at 50% while the run for the description shown is under
    way, "Translated by AI" when `machine_translated_fields` holds
    `overview`. An episode the hero describes follows its season's run and
    its own row's fields. A failure says nothing; More offers the action
    again.
  - The player over the page, or Back, stops a run; an automatic one starts
    again when the page shows. A failed run does not start again on its own.

- **Edition, version, audio, and subtitles.** As tvOS ships them (D1; silo-apple
  `b90a86ea`, `TVPlaybackSelectorRow.swift` and `TVDetailHero.swift`; the
  design spec's squared selector row was not what shipped), with the
  Edition circle every Silo client shows for a title with two editions or
  more (silo-roku#62; silo-apple#1127). On a movie, and on a series for its
  active episode, the circles after Play and Start Over choose what the
  start plays, and a readout above the action row shows the
  choice. The readout takes no focus: the labels VERSION, AUDIO, and
  SUBTITLES at white 48% (23 px Bold), each followed 6 px later by its
  value at white 82% (23 px Medium), inline, 20 px from one value to the
  next label, within 1031 px, 44 px tall, 18 px above the row (5.9). When
  the line would pass 1031 px, the longest values share what is left and
  end in an ellipsis. Until the item's watch state and the profile's
  `playback.preferred_quality` are read, each value is
  a white 14% bar and the three circles are dimmed and passed over by Left and Right
  (tvOS disables them), and Edition is not there; once read, Edition shows
  for two editions or more, Version opens when the current edition has two
  files or more, Subtitles always opens, and Audio opens when the
  version has an audio track. A circle that is not there never takes focus. Each opens its
  menu, tvOS's 560 px popover: 14 px under the button when its rows fit
  above the screen's 48 px inset, else 14 px above the readout when they
  fit there, else on the side with room for more rows, showing those and
  scrolling the rest, so it never covers the button or the readout (5.9).
  In it, the menu's name in capitals, then up to seven rows at a time,
  each a title over its detail,
  the current choice checked, the highlighted row white with black text.
  OK chooses, and Back, Left, or Right closes it, leaving focus on the
  button, which stays drawn focused while its menu is open. Track rows use
  tvOS's vocabulary (`TrackLabels`): a track's own title shows only when it
  says something its language, codec, layout, and flags do not.
  - Edition is the cut the viewer watches, Version which file of that cut
    plays (silo-roku#62, the rule every client follows). Edition, before
    Version, offers each edition by its `edition_raw` ("Director's Cut",
    or "Standard" for the unnamed one) over how many versions it has ("2
    versions"), with no Auto row; editions are the versions' `edition_key`s
    in server order, a later part of a multipart file left out. It opens on
    the edition the profile last played (`user_data.last_edition_key`, else
    the edition of `last_file_id`). With nothing played, it goes by the
    edition's name first (the unnamed edition or a standard or default cut,
    then a theatrical one, then any other), since the edition is which film
    the viewer watches. Among the editions of that name it compares each
    one's Auto file: a file within `playback.preferred_quality` (or with no
    preference) before one above it, before an unknown resolution; then the
    higher resolution within the preference, or the lower above it; then
    HDR before SDR; then the server's edition order. File size is not
    compared across cuts.
    Picking an edition puts Version back on Auto. Its spoken value is the
    edition's name.
  - Version offers Auto ("Best match for this device") and the current
    edition's files: "2160p · HEVC · DV · TrueHD" (resolution, video codec,
    DV or HDR, audio codec) over its video codec, container, and size
    ("HEVC · MKV · 58.31 GB"). Auto plays the best file of the current
    edition for `playback.preferred_quality`, never another edition's: the
    first file in silo-server's version order (resolution rank, 480p to
    4320p, then HDR before SDR, then the larger file, then list order)
    among those the preference allows, else the lowest resolution above it,
    else a file of unknown resolution (`playback.intent.bestOf`). A later
    part of a multipart file is not Auto's choice, except that while the
    item has a resume point (a saved position, played or not, as Resume
    reads it) and the profile last played one in the current edition,
    Auto resumes it and Start Over starts that presentation's first part.
    A finished item (the server zeroes its position) or an unstarted one
    starts at part 1. Play starts the file
    the page shows, unpinned,
    naming its edition so a file gone since the page read it is replaced
    within that edition. The readout shows resolution and range: "Auto ·
    2160p · DV", or "1080p" for a version chosen. A version chosen is
    pinned: the start sends `allow_alternate_versions: false`, as tvOS does.
    A start without the page (Continue Watching, a deep link, Up Next)
    still plays the file last played.
  - Audio offers Auto ("Use your Playback audio preference") and
    each track in the version's order, by language, with its title,
    codec, layout, Default, and Preferred (the server's
    `effective_audio_track_index`); under Auto the menu marks Auto and the
    track the readout names, as tvOS does. The readout names that track
    ("Auto · English · EAC3 · 5.1": the server's effective track, else the
    default, else the first) or the one chosen ("Japanese · AAC · Stereo").
    The effective track knows no device, so under Auto playback can start on
    another track in its language that the Roku plays unconverted (section
    9.7); the player's Audio tab names the track that plays.
  - Subtitles offers Auto ("Use your subtitle preferences"), Off ("Start
    without subtitles"), and each track in tvOS's order: the subtitle
    language the watch projection reports in effect
    (`effective_subtitle_language`, which a pick here can move to the
    series) first, the others by name, tracks without a language last, and
    within a language by format (SRT first, bitmap formats last), then full
    dialogue, forced, and SDH, the default first; the player's subtitle
    track list (5.7) has the same order and words (5.9). The readout names what Auto plays beside the audio in effect,
    by the profile's preferences (section 9.7) over the version's tracks
    ("Auto · English (Forced) · PGS", or "Auto · None"), "Off", or the track
    chosen ("English (SDH) · SRT"). Auto's audio is the track a start that
    names none plays, as the server resolves it: the effective track, unless
    this Roku would play it converted and a main mix in its language plays
    as it is with at least the channels the conversion keeps (most channels,
    then Atmos, then codec), which the map step works out from the same
    audio probe a start sends (`playback.options.startAudio`; a TrueHD 7.1
    default reads "Auto · English · EAC3 · 5.1" beside an E-AC-3 5.1 track).
    A subtitle the server refused for the file this session (a `subtitle_*`
    terminal that is not retryable, such as a bitmap track it cannot burn
    into an HDR video) reads
    "Auto · None", and the player's Auto does not ask for it again
    (`playback.refusedSubtitles`); with a fallback subtitle language set,
    both pass over it and take what plays without it (section 8.5), and
    the player asks for that at once when the refusal comes; nothing in the watch projection says so
    before the first plan.
  - Changing the version keeps an audio or subtitle choice the new version
    has at the same ordinal and otherwise goes back to Auto; Auto stays
    Auto, as tvOS re-resolves them.
  - An audio or subtitle pick that changes the choice is saved to the
    server's track preferences, for the series on an episode (D2, section
    8.5); picking Auto clears it, and OK on the value already chosen saves
    nothing (section 5.9). After Auto in Subtitles, the readout at once
    names what Auto plays without the subtitle the profile chose on the
    item; once an Auto pick's write lands, the page reads the item's tracks
    again and the readout follows what the server now resolves (5.9). The
    page starts each item on Auto, except where the profile chose before:
    the subtitle the server reports the profile last chose on the item
    (`effective_subtitle_track_signature`), unless the fallback subtitle
    language is in use and it is only a similar track, which leaves the page
    on Auto (section 8.5; tvOS has no such exception), or Off when its subtitle mode is
    off and forced subtitles are hidden, as tvOS seeds it; and the audio
    track the profile chose for the series or movie. A version lasts while
    the page does, as on tvOS; the server records the version played as
    `last_file_id`, which Auto plays next time.
  - Play, Resume, and Start Over start the version and tracks chosen
    (section 9.3); Auto leaves each to the start path. After the player
    closes, the page keeps the choice where the item still has it.
- **Series below the hero.**
  - Season pills: 52 px tall at y 694, 22 px text (SemiBold when selected),
    padding 24, 12 px apart. Selected: white 20%; resting: white 5%; focused:
    white with black text. No outline and no scaling. The selected pill is
    centred. The pills, Watch Party picker and Shuffle use the season
    number in the interface language ("Season 2"), even when the server
    supplies a custom title. Season 0 and seasons marked `is_specials`
    read "Specials".
  - Season order: Specials (season 0) first, then numbered seasons in order,
    as the server, the web app, and every Silo TV client list them. A
    series opens on a numbered season, never on Specials unless they are
    asked for or are its only season. Resting on a pill switches to that
    season (after 300 ms on Roku; 5.9).
  - The episode rail is one row across adjacent seasons. The pill follows
    focus across a season boundary; a pill moves the row to its season.
  - After `GET /api/v2/capabilities/unavailable-episodes` grants access, read
    `GET /api/v2/catalog/items/{seasonId}/unavailable-episodes` for each
    loaded season. Hide gaps on older servers and when the feature is off.
    Compare dates with the local day. Today and later are Upcoming. Earlier
    dates are Missing. Keep both out of playback, Next Up and shuffle.
  - Fold more than three consecutive missing episodes into one card. OK
    expands it. OK on either Fold card returns to the original stack.
    The Roku remote uses Options on a stack instead of a long press so OK
    can always expand the group. OK on a single missing card focuses the
    action in the header. Press OK again to confirm. Upcoming cards have no action.
  - When Requests status allows missing seasons, read each affected
    season’s `request-state`. Send its offer unchanged to `createRequest`.
    Notify me and Stop Notifying Me use the series follow endpoint with
    `catalog_season_id`. After a write, wait for the loaded seasons to
    refresh. Retry only reads status again. It never resends the write.
  - Stills: 360×200, radius 18, 40 px apart. The first sits at x 116, and
    nothing shows left of x 100. The focused still holds the leading slot
    until the last one is fully visible.
  - Played episodes are dimmed by black 35% and carry a 25 px check disc. A
    progress bar (5.2) shows the resume point.
  - Captions, 18 px below: "S01E02 · Title" in 20 px SemiBold at 45%, over
    "Feb 18, 2026 · 52m" in 17 px Medium at 32%, white and white 92% when
    focused or current, as other card captions; they do not drop.
  - The current episode, the one Play acts on, keeps the focus outline and
    bright caption without the lift while focus is elsewhere, such as on Play
    after opening an episode from Continue Watching (tvOS's `isCurrent`).
  - A focused episode updates the hero's metadata line (series rating · air
    date · runtime · ratings · Season N · Episode M) and synopsis. The air
    date and runtime come from its card at once; its ratings follow when
    its item is read, once focus rests 150 ms (assumption AG-270). OK
    plays it.
  - On a series, Play targets the active episode: first the play target
    (section 8.3) or the episode card that opened the page (Continue Watching
    or a search result), in that episode's season, then the last episode
    focused; switching season makes its first episode active, as both
    existing apps do.
- **Multi-episode rows** (silo-server #5477). A file that holds several
  consecutive episodes (named like `S12E15-E16`) is one row of the season's
  episodes, its first episode's, carrying `episode_number_end` and the later
  episodes in `spanned_episodes`, which are not rows of their own
  (`source/catalog/episodeRange.bs`, matching silo-server's
  `web/src/lib/episodeRange.ts`).
  - Its card's caption reads "S01E04–E05 · Title" (`catalog.episodeRangeTag`,
    padded as `catalog.episodeTag`) over "2 episodes"
    (`detail.episodeRangeCount`) after a 20 px stack mark, then the air
    date and runtime. The title is the first episode's own title, as
    stored ("Aliens of London (1)"), never a title combined from the
    episodes'. The audio guide reads the range as "Season 1, Episodes 4 to
    5" (`detail.episodeRangeSpoken`).
  - Described by the hero, its metadata line ends "Season 1 · 2 episodes",
    its synopsis is the first episode's "Title · overview", and
    Play reads "Play S1:E4–E5" or "Resume S1:E4–E5"
    (`detail.playEpisodeRange`, `detail.resumeEpisodeRange`).
  - When its episodes' descriptions differ (trimmed) and the profile shows
    them, tabs "E4", "E5" (`detail.episodePartCode`, spoken
    `detail.episodePartSpoken`) sit 8 px under the synopsis, which gives up
    a line for them, so nothing below moves: compact season pills, 36 px
    tall with 20 px labels, as tvOS's `TVHeroEpisodePartTabs`. Up from the
    action row reaches them; moving focus onto a tab selects it, and the
    synopsis shows that episode's "Title · overview". The first is
    selected whenever the hero describes the row anew, after the series
    info or playback too. Play still plays the video.
  - An episode folded into another row's video, opened directly (a search
    result or a Continue Watching card), keeps its own identity, as on
    Android TV: Play plays it, the hero describes it by its own number,
    title, and description, and the rail rests on the row that plays it. A
    pill in the credit line's place, above the readout, reads "2 episodes ·
    Part of S12E15–E16 · Title" (`detail.episodePartOf`) after the stack
    mark; Up from the action row reaches it, and OK makes the row active
    and focuses it on the rail. Focus landing on that card does the same.
- **Cast and recommendations.**
  - After the hero on movies, or the episode rail on series, show Cast &
    Crew, then Trailers & More, then a movie's box set, then Related Movies
    or Recommended Series, then Details. Cast
    preserves server order and displays up to 24 people with 200 px
    portraits, names, and characters. Missing portraits use initials;
    entries without a person ID remain readable but cannot open a person.
    Focus follows Home's card treatment: a centred 1.05 lift with a round
    shadow, a 4 px white outline at 70% inside the circle, and highlighted
    captions. The low tier uses the outline without lifting. Names wrap to at most two lines, with the
    character 6 px below; both captions stay clear of the lifted portrait.
    All supporting rails use floating focus: cards remain stationary until
    selection crosses the visible edge. Selection and viewport position
    survive Back and screen reconstruction. Poster cards use Home's
    outlined lift and shadow, or the list's ring without lift on the low
    tier.
  - Recommendations preserve server order, show up to 12 movie/series
    poster cards, and open the existing detail route. Their two-line captions
    are centred 16 px under each poster, staying put under the Home-style
    focus lift. Their request starts
    900 ms after primary detail loading; placeholders are not focusable,
    and empty or failed responses remove the whole section. Up and Down
    move between available sections; late responses do not take focus.
  - OK on a cast card with a person ID opens the person's page; Back from
    it returns to that card.
- **Box set row** (tvOS's `TVBoxSetRow`), on a movie's page only.
  - With the recommendations' read, the page asks
    `GET /api/v2/catalog/search/capabilities` whether the server has box
    sets, unless a page this session already heard yes from it (only a yes
    is kept); then `GET /api/v2/catalog/items/{id}/box-set`, with the
    page's `library_id` when it has one. No `box_set`, or a 404, shows no
    row. The row reads again when the page shows again and after Mark as
    Watched; a failed reread keeps it.
  - The box set's title as the heading, then as many of its films in
    release order as fit across without scrolling, six posters (seven on
    the low tier) less one for the Explore all card Home rows end with,
    which opens the box set's page. The row starts at the first film; when
    the movie on screen would not fit, it slides so that film follows the
    one before it, ending at the last film. The movie on screen carries a
    THIS FILM pill and no card menu, and Down into the row lands on it; OK
    on it does nothing. Another film opens its page in the box set's
    library; Options opens its card menu. Back to the page returns focus to
    the card it left, Explore all included.
- **Trailers & More** (tvOS's `TVTrailersRail`).
  - The item's local extras (`extras` on `GET /api/v2/catalog/items/{id}`:
    trailers, teasers, featurettes, behind the scenes, and the rest) in
    server order, up to 24 (assumption AG-360). The rail shows only when
    the item has one, and needs no request of its own. Remote videos
    (`videos`, YouTube) are left out (5.9).
  - Cards are 470×264 at radius 18, 48 px apart, the first at x 116, with
    the extra's still (`still_url`, a root-relative signed path read
    against the server's origin); without one, `#15171C` with a 48 px
    film glyph at `#EDEDED` 60% in the centre (tvOS's `TrailerCardLabel`).
    A 60 px black disc at 55% (72% focused) with a 24 px play glyph sits
    at the centre. Centred 14 px under the card: the extra's title (21 px
    SemiBold, `#EDEDED` at 92%), else its kind ("Trailer", "Featurette",
    "Behind the Scenes"; "Extra" for a kind the client does not know), and
    5 px under it its runtime ("2:31", "1:02:03"; 17 px Medium at
    `#EDEDED` 60%).
  - Focus draws Home's 4 px white outline at 70% inside the card's edge (3 px
    in HD) and brightens the title to full `#EDEDED`, with Home's shadow; the
    card does not lift and the caption does not drop, as both tvOS detail
    pages pass `TVTrailersRail` `focusScale: 1.0`. The same on every tier.
    Floating focus and the selection kept across Back and rebuilding, as
    on the other supporting rails.
  - OK plays the extra in the player from its start, through protocol v3
    like any item; Back returns to its card. The page does not read its own
    watch state again afterwards.
- **Theme music** (tvOS's `ThemeMusicCenter` and `ThemeMusicController`).
  - It plays while the profile's `ui.theme_music_enabled` is on for this
    Roku and `GET /api/v2/catalog/themes/capabilities` answers `available`
    with `allowed` not false. The theme is the first song of the item's
    `themes` set. On a series it is the season's, once the season shown is
    read (`GET /api/v2/catalog/items/{season}`), the series' playing on
    meanwhile; a season item without a set keeps the series' theme, and an
    empty set plays nothing. A series page starts nothing before its
    seasons are read.
  - `POST /api/v2/catalog/items/{owner}/themes/{theme_id}/playback` gives a
    short-lived grant for the theme, the request listing what the Roku's
    Audio node plays (MP3, AAC in MP4, M4A, or ADTS, and FLAC; AG-362); the
    server converts any other theme to AAC in MP4. The grant's URL,
    relative to the server or on a proxy's origin, plays in an Audio node
    without account credentials and is never logged.
  - It plays only while its page is the screen on top, and waits, paused,
    while the page is still loading. Any screen over the page (a person,
    another detail page, Settings, the player) stops it at once, as tvOS's
    page stops its theme when a route is pushed over it, and the page
    starts it again from the beginning when it is back on top. Leaving the
    page (Back, a deep link, a phone's launch), switching profile, and
    signing out stop it. The screen host reports every navigation, whatever
    caused it, through one call (`themeMusicNavigated`); a page that is
    not shown reports nothing, so a late answer under another page cannot
    take the player from the page on top.
  - It plays once to its end and then stays silent while the page stays
    open; shown again after another screen, the page plays it again. With
    `ui.theme_music_loop` on, an original file loops in place and a
    converted one replays with a new grant. A refused grant leaves the
    page silent until it is shown again; a stream that fails is retried
    once with a new grant.
  - Reads (AG-363). The two settings (`GET /api/v2/settings/values/effective`)
    and the capability are read when a page needs them, and each answer
    stands for 60 s; a failed read counts as off. Each read carries the
    profile it was asked for and is dropped once another profile or server
    is open. One read of each kind is on its way at a time. Settings' own
    read of the values replaces the player's and drops one sent before it.
    Each grant carries the player's generation, so a grant that lands after
    a newer theme, a stop, or the page's release is dropped; a season's
    set is read once per profile.
- **Person page** (tvOS's `PersonDetailView`), a pushed page without the
  bar.
  - Header: a 300×450 portrait at (80, 48), radius 12 with a 1 px white
    10% outline, on `#15171C` with the name's initials (up to two letters,
    84 px SemiBold at 60%) when there is no photo or the photo fails to
    load. The
    text column starts 48 px right of it and 10 px lower: the name in
    72 px Bold, up to two lines; 22 px below, the badges; 22 px below them,
    the biography in 26 px Regular at 60%, up to seven lines, 920 px wide.
  - Badges, in order: "Born Apr 25, 1940", then "Died Jul 1, 2004" or,
    without a death date, "86 years old", then the birthplace. Each is 20 px
    Regular text in a 36 px `#0E0F12` capsule with 16 px of padding, 12 px
    apart. A date that does not parse shows as the server sent it.
  - 48 px below the taller of the portrait and the text: "Filmography" in
    36 px SemiBold, with the count 16 px after it in 22 px at 60% ("57
    titles", "1 title", "0 titles"; "40+ titles" while the server gives no
    total and more remain). 20 px below, the filter pills All, Movies, and
    Series, drawn as the season pills; Movies and Series show unless a
    one-card read finds the person has none of that type. A pill that
    drops out leaves the highlight on the same filter; if it was the
    chosen one, All is chosen and read. 28 px below the pills,
    Browse's six-column grid of 260×390 posters, the person's credits
    newest first, 40 a page.
  - Focus opens on the selected pill. Left and Right move along the pills
    and OK reads that filter's titles; resting on a pill does nothing.
    Down enters the grid, and the page moves up in 0.25 s (at once on the
    low tier) so the grid sits at Browse's place (y 332) with the pills
    above it; Up from the grid's first row returns to the pills and the
    page moves back. OK on a card opens its detail page. Back returns to
    the detail page below.
  - The page waits for the person read behind the spinner. A missing
    person says "Person not found" with Back; another failure says "Can't
    load this person." with Retry. A person without titles shows "No
    titles found" / "There are no movies or series linked to this person
    yet." in the grid's place; failed titles show "Can't load this
    person's titles." with Retry, which Down reaches from the pills, and
    the page moves up as it does for the grid, so Retry stays on screen
    under the tallest header. Both centre 210 px below the grid's top
    (tvOS's 420 px minimum height), except that under a tall header the
    empty state, which takes no focus and so never moves the page, rises
    to end at the action-safe line (y 1026).
  - Returning to the page, or rebuilding it after memory pressure, keeps
    the filter and the focused card.
- **Details.**
  - The header "Details" is 36 px SemiBold, 14 px above the table.
  - The table is one column, up to 1400 px wide. Labels are 260 px wide,
    uppercase 18 px Bold, letter-spaced, at 50%; values sit 64 px to the right
    in 22 px Regular. Rows have 22 px vertical padding and 1 px white 8%
    hairlines between them.
  - Rows: Director; Writer (or "Written by" without a Screenplay credit);
    Studio, Network, and Country (up to three names each); Genres (5.9); and
    the release or air dates in long form ("December 15, 1995").
  - The table is one focus stop, drawn with a white 6% fill.
  - Sections are 64 px apart, with 140 px below the last.
- **After the player closes** (D8). Focus stays on the same episode when it
  was stopped partway, a rewatch included. When this playback finished it
  (its video reached its end rather than ending early, section 5.7; Up
  Next was showing in its prompt window and the video did not end early; or Skip
  Credits skipped credits that run to the end and playback was still in
  them), whether or not the server already counted it watched, focus moves
  to the next episode in play order, played or not. If that episode is in the next numbered season (by
  number, so gaps are skipped), the page shows that season. Specials sit
  before season 1 on the rail, so the last special moves on to season 1's
  first episode. A finished finale stays, and a regular episode never moves
  into Specials. After Up Next played on,
  the same rule applies to the last episode played, and the page switches to
  that episode's season if the chain crossed into another.

**Episode spoiler hiding.** Two profile settings, as tvOS
(`EpisodeSpoilers`, `EpisodeSpoilerPreferences`) and Android TV apply
them: `catalog.hide_unwatched_episode_images` ("Blur unwatched episode
images") and `catalog.hide_unwatched_episode_overviews` ("Hide unwatched
episode descriptions"). Both default to off and roam with the profile
(section 8.5). The server never changes catalog answers for them; the
client hides, and only an episode's own still and description. Series and
season artwork and overviews always show.

- **Unwatched.** An episode with no watch state, or one neither played,
  in progress (`is_in_progress`), nor at a saved position
  (`position_seconds` > 0). An in-progress episode shows everything. A card
  marked watched since it was read (its Options menu, or the detail page)
  shows its still when it is next drawn, and one marked unwatched hides it
  again, as tvOS's played override does.
- **Which picture.** The provenance the server gives for the picture
  shown: `still_is_episode_still` on an episode row's still,
  `poster_is_episode_still` on a poster card, and on a landscape card
  `backdrop_is_episode_still`, or the poster's when the backdrop falls back
  to it. `false` is never hidden; `true` or an absent field is hidden, as
  the server asks for unknown sources.
- **Cards.** The series page's episode rail, Home and library rows
  (Continue Watching, Next Up, and episode posters), Browse and list grids,
  Search results, and Up Next's On Deck cards blur a hidden still in
  place: the card, its frame, check disc, progress bar, and caption stay
  as they are (tvOS blurs at radius 24; section 5.9 for Roku's blur).
- **Home hero.** For a card whose hero backdrop is the episode's own
  picture, the hero shows no backdrop and no wash, as tvOS's marquee drops
  it; an episode card with its series' backdrop (`series_backdrop_url`)
  keeps that. A hidden description leaves the synopsis empty; the series
  title and the "S1 E3 · Title" line stay.
- **Series hero.** The backdrop is always the series', so only the
  description hides: the synopsis line reads the episode title alone, not
  "Title · overview".
- **Up Next.** The pick's overview is left out; the series title,
  "S1:E2" and title, and air date and runtime stay.
- **Settings.** Playback's Spoilers section, after Episodes (section
  5.8.1).
- **When it applies.** Each page with the top bar (Home, a library tab,
  For You, Calendar) reads the settings when it starts: first
  `GET /api/v2/settings/contract/capabilities`, and only where that is
  available at manifest revision 17 or later with batched effective reads,
  `GET /api/v2/settings/values/effective` for the two keys, on their own
  so an older server's 422 cannot fail another read. A server without them
  hides nothing, and Settings shows no rows for them. A failed read keeps the
  profile's last answer this session. Settings applies what it reads and
  saves at once: the rows, grid, and hero beneath it draw their episode
  cards again. Before a profile's first answer in a session nothing is
  hidden (section 5.9).

### 5.7 Player

The player's chrome follows tvOS (D9; silo-apple#1449's menus beside the
timeline), keeping Roku's caption modes in the Subtitles menu (criterion
4.8).

- **Controls over a film or an episode** (`TitleHud`), as silo-apple's one
  player HUD (silo-apple#1692), which Android TV shares (silo-android#1680).
  A TV channel keeps the overlay under this one until it takes these over.
  - Layout: x 80 to 1840. At the top left the title, or an episode's series
    title, with a line of facts under it ("S1 · E4 · The Old Church · 48m",
    or "2024 · 1h 42m"); at the top right the time of day over when the title
    ends. At the bottom the timeline, the buttons, and the first row's
    heading with the tops of its cards.
  - Timeline: 8 px (14 px focused), always with a small white playhead, which
    grows while focused and again while a spot is picked. Section 9.8's
    ranges are bands in the shared colours and each chapter start is a gap.
    Under it stand the time played, the chapter's name, and the time left.
  - Buttons: named capsules, 66 px tall and 14 px apart: Pause or Play,
    "Return to E1" (below), Subtitles, Audio (with more than one track),
    Playback, and Next episode for an episode, which opens Up Next; in a
    shuffle of films it is named Pick Another. There are
    no skip or Close buttons. One button may stand in the corner at the right:
    Skip Intro, Skip Recap, or Skip Credits, else "Return to 18:50".
  - Rows under the buttons, Info always last. A row that has focus lifts the
    controls to show it whole.
    - Chapters: cards with the server's chapter picture, else the seek
      preview at its start, else its number. With no pictures at all the cards
      are text. It opens on the chapter playing.
    - Next Episodes (the episodes after this one, also of the next season, up to 10), else On Deck:
      a picture on a solid strip with a play symbol, "E3" ("S2 E1" outside
      the season playing), the length, and the title, so that it is not taken
      for Chapters. An unwatched episode's own picture is hidden as on its
      cards elsewhere, when the profile asks for it. A
      shuffle has a row with its one pick, "Next Episodes" or, for a film, "Up
      Next"; OK plays it as Play Now does, so there is no way back. None of them
      shows in a Watch Party.
    - Info: the description beside Video, Audio, Subtitles, and Playback. OK
      opens full Info.
    - A name that needs more room gets two lines on a picture card and four on
      a text card; a longer one rolls up inside its card after 1.5 s of focus.
  - Showing and hiding: Up, Down, and OK open the controls on Pause, and that
    press moves nothing else. Up from the buttons is the timeline, Down from
    it the button left last, and Down from the buttons the first row. A row
    opens at what plays each time the controls open. They
    hide 5 s after the last key under the same conditions as on a channel.
    With the picture paused and the controls hidden, a chip at the top right
    says Paused.
  - Skips: Left and Right over the picture skip by the profile's values and
    show the timeline alone, lower, for 3 s. The first press seeks at once,
    and presses within 0.35 s of each other add up to one more seek. Holding
    runs the rate ladder on that timeline.
  - Picking a spot: OK on the timeline holds the picture still, Left and
    Right move the spot, OK or Play goes there, and Back drops it. The
    buttons and rows are gone meanwhile. A Watch Party member who may not
    seek cannot pick one, and has no Chapters.
  - Going back: after a jump of more than 30 s (a spot picked, the rate
    ladder, or a chapter) "Return to 18:50" stands in the corner for 6 s with
    a fill running over it, and stays while it has focus. A skip pill has the
    corner first. After a title picked from a row, "Return to E1" stands
    after Pause for 30 s from the new title's first picture, never goes while
    the controls show, and plays the first title where it was left; a second
    pick in that time still leads back to the first title. Neither shows in a
    Watch Party, and the first goes when another version starts.
  - A menu opens above its button. Full Info stands alone over the picture
    under an even 55% shade, 1600 by 660 px: the name, facts, and description
    at the left, the File row and every stat at the right. OK closes it too.
    Chapters and Info are not in the Playback menu.
  - The buffering card (below) does not take focus as it appears; Up from the
    timeline reaches it. It waits while a button stands in the corner.
  - Chapter pictures: the watch details carry each chapter's picture with an
    address good for 15 minutes. While the controls show and pictures are
    missing, the player reads the details again every 10 s, until three reads
    in a row bring nothing; and before the addresses run out. Text cards
    become picture cards only while no row has focus. On the standard memory
    tier the pictures around the current chapter load 5 s into the title.
- **Controls overlay on a TV channel** (`ControlsOverlay`). Where the points
  below differ from the ones above, they describe a channel.
  - Gradient: covers the bottom 600 px, clear to black 94% with cubic
    ease-out coverage. It reaches about 72% behind the series line and 76%
    behind the title and episode tag, keeping all three readable over bright
    video without changing their size or placement (5.9).
  - Layout: left-aligned on the tvOS safe area, x 160 to 1760. Top to bottom:
    - on an episode, the series title in 20 px Medium at 65%;
    - the title in 36 px SemiBold, with "S1 · E2" in 20 px Regular at 60%
      10 px after it on the same line (a movie shows its title only);
    - the scrubber;
    - the time row;
    - the buttons.
  - Scrubber: 7 px tall, 12 px while scrubbing, white at 24% (35% focused,
    48% scrubbing) with the played part white. A 30 px knob shows while the
    scrubber is focused, or 42 px with an 8 px white 55% ring while
    scrubbing. Every intro, recap, credits, and preview range (section 9.8)
    is a band in TheIntroDB's segment colours, which every Silo client
    shares: intro #51A2FF, recap #FF8904, credits #C27AFF, preview
    #00D3F2, at 34% (45% while the scrubber is focused or scrubbing). A
    band covers its range's share of the runtime, clipped to the track,
    over the played part and under the knob and preview card, so a range
    stays visible once the playhead passes it; overlapping ranges are each
    drawn, and there are no bands while the runtime is unknown. Each
    chapter start after the first is a tick, as tvOS draws it: 3 px wide
    (4 px while scrubbing), 14 px taller than the track, white 85%, over
    the played part.
  - Time row: elapsed on the left and "−12:34" on the right, both white,
    28 px SemiBold with monospaced digits. While the viewer scrubs or the rate
    ladder runs, both follow the position being chosen and change with it;
    cancelling returns them to the playing position.
  - Buttons: 66 px tall, 10 px apart.
    - Left: skip back, play/pause, and skip forward, circles with no
      labels.
    - Right: Up Next (a circle, while it has something to show: a next
      episode or an On Deck item, or either still loading); the menu
      buttons, capsules with a glyph and the menu's name in 24 px SemiBold
      (19 px of padding, the glyph 10 px before the name): Audio (with more
      than one audio track), Subtitles (always on Roku; 5.9), and Playback;
      and Close (a circle).
    - At rest they are black 35% with a 1 px white 22% ring; focused, they are
      pure white with a black glyph and name, without scaling. The open
      menu's button rests on white 22%.
  - Focus: the controls open with focus on the scrubber.
  - While a menu is open the controls stay in view with nothing focused
    (no knob on the scrubber); the title block keeps clear of the menu's
    widest panel (tvOS's `trailingClearance`: 650 px for Audio, 700 for
    Subtitles, 1120 for Playback) and hides under the Chapters strip; the
    skip pills are covered, their timers held, as under Up Next. The
    controls hide under Info. Opening a menu drops a seek being chosen,
    merged skips, Replay's step, and a hold still timing.
  - Captions: Roku's are hidden while the controls show and return as they
    hide (5.9).
  - Showing and hiding: a title starts on black behind the spinner, with
    the controls hidden and only Back working; from its first frame keys
    show them, and Left and Right skip. A stall later neither shows nor
    hides them. They hide 5 seconds after the last key unless playback is
    paused, buffering, or seeking, a seek is pending, or a panel is open.
- **Status and notices.**
  - A start, a stall, or a reconnection's reload shows the 128 px spinner
    (5.8) without text, centred on the picture (Up Next's frame while it
    shows, 28 px under Info while it shows, and left of an open menu's
    clearance). It appears after 0.5 s
    of loading or buffering and stays at least 0.5 s.
  - Roku's own busy states (5.9) show by name with a small spinner in a
    capsule at the top right (y 124, right edge 1760), in 20 px Medium at
    82%, after 1.5 s.
  - Notices and Reconnecting show as a centred card at y 140, at most 760 px
    wide, radius 28, filled `#1A1A1A` at 88%. The card holds a symbol, a
    30 px SemiBold title, and a 24 px message at 72%, for example
    "Reconnecting…" / "The connection to the server was lost. Playback will
    continue where you left off."
  - Notices draw over the menus.
  - The buffering card follows tvOS's (`TVBufferingQualityPill`): a glass
    card at the top right, at y 140, below any notice. The prompt reads
    "Playback keeps buffering" over "Try a lower quality to keep watching",
    with Lower quality and Keep quality; the undo card reads "Quality
    lowered to stop buffering" with Restore quality. A 4 px track along its
    bottom drains over 15 s and stands still while paused. A skip pill
    (Skip Intro, Skip Recap, or Skip Credits, timed or back with the
    controls), Up Next, a menu, and the error screen hold it back with its
    time left. With the controls hidden, OK presses the lit capsule and Left
    and Right move between the prompt's two; with them shown, the card takes
    focus as it appears and Down returns to the scrubber. Back on the
    prompt keeps the quality and on the undo card only hides it, after a
    pending seek and before Skip Intro. "Quality lowered to stop buffering"
    and "Can't lower quality for this video" show as information notices
    for 5 s (section 9.7).
- **Menus** (tvOS's `TVPlayerMenu`, silo-apple#1449). Each menu button
  opens its own menu above the timeline, at its right end on a TV channel, where
  Down with the controls hidden opens Info at the top of the screen.
  - A menu: 570 px wide, its bottom right corner at x 1760, y 764, padding
    20, radius 28, filled `#1A1A1A` at 88% with a 1 px white 14% stroke, as
    tall as its sections up to the whole rows that fit 540 px, which scroll
    a row at a time showing whole rows only (5.9). Sections are 18 px apart, each under a
    14 px SemiBold uppercase header at 50%, 14 px in and 8 px over its rows,
    which are 2 px apart. A section without rows shows no header.
  - Audio: AUDIO, the version's tracks, each led by its language and its
    own title cleaned as the detail Audio Tracks menu cleans it (5.6), with
    codec, layout, and Default on the line under. Focus opens on the track
    playing.
  - Subtitles: TRACKS, a Subtitles row naming the plan's subtitle (Off,
    else "English (Signs & Songs, Forced)", with "Not showing" or
    "Loading…" after it as Roku draws it), which opens the track list in the
    menu's place while the plan lists tracks, and a Captions row naming
    Roku's caption mode, which opens its picker (section 9.7 and 5.9); and
    OPTIONS, Search Subtitles… while a plan plays and the server has not
    said its subtitle providers are unavailable (Search Subtitles, below).
    tvOS's AI subtitles, Timing, and Style have no Roku counterpart (5.9).
    - The track list: SUBTITLES, Off and the plan's tracks in the detail
      Subtitles menu's order and words (5.6): the watch projection's
      `effective_subtitle_language` first, the other languages by name,
      those without one last, and within a language SRT, ASS, SSA, WebVTT,
      TX3G, PGS, then the rest, full before forced before SDH, the default
      first (tvOS's `SubtitleDisplayOrder`). A track only the plan lists (a
      sidecar the projection does not name) takes its language's place
      here and is not in the detail menu, as on tvOS. Focus opens on the
      track that holds.
  - Playback: Chapters (when the playing version has chapters) and Info,
    which open in the menu's place; PICTURE, the Quality row; and PLAYBACK,
    Auto-play next for an episode outside a Watch Party, and Stats, which
    opens in the menu's place. Chapters, Info, and Stats lead with their
    glyph. tvOS's Aspect, Speed, and Sleep timer have no Roku counterpart
    (5.9).
    - Quality shows only when the plan offers a choice beyond Auto and
      source aliases, else a line naming the quality. Its value is the
      checked choice ("1080p (8 Mbps)"); with no row checked, the session's
      quality preference as tvOS names it ("Up to 1080p HD", "4K"), so it
      reads Auto only while Auto is checked; "Switching…" while a switch
      runs, when it opens nothing. Each entry is named by its display name,
      else its label. The check, as tvOS lights a row: Auto under an Auto
      preference; else the plan's `active_quality`; else the row a
      preference names exactly (a rung chosen here). A saved resolution
      under a plan that reports no rung checks nothing.
    - Auto-play next is a toggle: OK flips it, the menu stays open, and the
      choice lasts for the session.
    - Chapters: a glass strip the transport's width (x 160 to 1760), its
      bottom at y 764, padding 16, radius 28, of 256 by 144 cards 10 px
      apart, each inside tvOS's row button (14 px across, 11 px down, radius
      18): the seek preview at the chapter's start, cut from the preview
      sheets and scaled to fill the card (tvOS's `chapterThumbnail`), else
      its number ("01") in 48 px Bold on a dark backing; its start time in an
      18 px tabular capsule, black 70%, 8 px inside the image's bottom
      right; and its title (an untitled one "Chapter 2", by its place) in
      22 px SemiBold 10 px under the image, after a 16 px play glyph on the
      chapter playing, the last whose start has passed, which rests on a
      white 14% wash. The focused card is white with black text. Focus
      opens on the chapter playing, centred; Left and Right move along the
      cards.
    - Info: 1100 by 380 at x 410, y 120, padding 30, in TITLE (series,
      title, "S1 · E2", "2024 · 1h 42m", overview, which takes the whole
      lines left, the last ending in an ellipsis) and NOW PLAYING columns 48
      px apart under the same headers. NOW PLAYING is tvOS's rows: Video
      (the resolution, and the picture's format unless SDR: "4K · Dolby
      Vision"), Audio ("English · EAC3 5.1"), Subtitles, Playback (Direct
      play, Remuxed by the server, or Transcoded by the server), and
      Chapter, the chapter playing, once the first has begun; then Roku's
      File row. The controls hide under it, and Info that opened over the
      hidden controls closes onto them while paused.
    - Stats: two columns of the plan's and player's non-secret state, 1040
      px wide, padding 28, at most 394 px tall, in the menu's corner, with
      the pickers' 18% outline.
  - Rows:
    - A track row has its language first in 22 px Medium, then a second line
      of title · format · Default · Forced · SDH in 17 px at 55%. It is about
      72 px tall.
    - A setting row is 48 px: its label (after a 24 px glyph box on rows
      that have one), its value in 22 px SemiBold at 72%, and a chevron on a
      row that opens something.
    - A focused row has a white fill with radius 10 and black text.
    - A check at the right marks the current choice.
  - A picker (Quality, Captions) takes the menu's place, its bottom right
    corner where the menu's was: 620 px wide, padding 34 by 28, its title
    30 px SemiBold 18 px over rows of 24 px Medium, as many whole rows as
    520 px hold, opening on the checked row near the middle; the checked
    row washed white 14% with a check (black on the focused row).
  - Keys: Up and Down move along a list's rows, Left and Right along the
    Chapters cards, and OK acts. Choosing a track, a picker's option, or a
    chapter closes the whole menu; a toggle leaves it open. Back steps out
    one level: the picker, then the page a row opened (the track list,
    Chapters, Info, or Stats, back on the row that opened it), then the
    menu. Closing a menu returns focus to its button, or leaves the
    controls hidden after Info opened with them hidden; a menu whose
    button goes closes, focus on the scrubber. Down from the scrubber
    returns to the button focused last (tvOS's `lastButton`).
  - `*` opens Playback over the controls on Roku players that pass the key
    on (section 5.9).
- **Remote keys.**

  Over a film or an episode the keys not named here do what the table says:

  | Roku key | Controls hidden | Controls shown |
  | --- | --- | --- |
  | Up / Down / OK | Show the controls on Pause; OK takes the corner's button while one shows | Move focus; OK activates, and on the timeline picks a spot |
  | Left / Right | Skip, with the timeline alone | On the timeline skip, else move focus |
  | Play/Pause | Pause and show the controls; resume without them | Toggle |
  | Back | Hide the timeline standing alone, else leave | From a row to the buttons, else hide the controls, also while paused |

  On a TV channel:

  | Roku key | Controls hidden | Controls shown |
  | --- | --- | --- |
  | Left / Right | Skip back / forward on release (the profile's values, default 10 s / 30 s); hold 300 ms for the rate ladder | On the scrubber, skip and hold as when hidden; elsewhere, move focus |
  | OK | Show controls | Activate the focused button; on the scrubber, commit a pending seek, else toggle play/pause |
  | Up | Show controls | Move focus |
  | Down | Open Info at the top of the screen | From the scrubber, move focus to the buttons; on the buttons, nothing (5.9) |
  | `*` (Options) | Roku's caption and audio overlay: the `Video` node keeps focus (implementation plan section 6.10) | Open the Playback menu on a Roku player that passes the key on; a Roku TV opens its own menu instead (section 5.9) |
  | Play/Pause | Toggle | Toggle; while a seek is pending, commit it and resume |
  | Replay | Skip back by the skip-back value clamped to 10–25 s (criterion 4.9) | Same |
  | Rewind / Fast-forward | Show the controls on the scrubber and start the rate ladder; each press steps up | Start the rate ladder; each press steps up |
  | Back | See below | See below |

  Rapid skips merge into one seek 200 ms after the last. Holds are timed from
  the press and release Roku reports, never from key repeats. Play that
  commits a seek while paused resumes with it, so a load the seek opens (a
  credential renewal's reload, a reanchor) plays, while OK's commit stays
  paused; Play/Pause leaves alone content that a newer load is about to
  replace (hardware run 9).
- **Rate ladder.** Speeds are 1, 2, 4, 8, 16, and 32× each way. Every 100 ms
  the position moves by speed × 2 seconds. Holding climbs 1→2→4→8 every 1.2
  seconds, and taps step up or down: the ladder is signed, so a tap against
  its direction steps down and a step past 1× reverses. After the release it
  runs on at its speed. OK (or Play) commits the new position; Back cancels
  it; Up and Down do nothing meanwhile. The rate chip sits at the scrubber's
  right end, its top 62 px above the scrubber's centre line (tvOS's 34 pt
  over the scrubber's 56 pt box): a 36 px white capsule with a black glyph
  and "2×" in 18 px Bold. Rewind and Fast-forward show the controls and
  run the ladder on the scrubber, as a Left or Right press does (section
  5.9). A hold of Left or Right with the controls hidden runs the ladder
  without them and shows tvOS's top-centre indicator: the 480 px thumbnail
  at y 180, the direction, rate, and time in a chip under it, a 520 px
  progress line, and the keys' hint.
- **Seek previews.** While the viewer scrubs, with Left/Right or at any
  rate-ladder speed, a 340 px card shows above the scrubber, centred on the
  scrub point and kept within the scrubber's ends. The card holds the
  thumbnail at 320×180 (radius 14) with the time under it in 24 px SemiBold,
  has radius 20, and is filled `#1A1A1A` at 88%; the title hides meanwhile.
  Thumbnails come from the server's trickplay sprite sheets for the file
  playing. A title without them shows the time where a thumbnail's would be,
  under "Previews aren't available for this title".
- **Search Subtitles**, as tvOS's SubtitleSearchMenu (silo-apple
  `791b1e0e`; assumptions AG-490 to AG-495).
  - Offered: the Subtitles menu's Search Subtitles… row shows while a plan
    plays a file. The player reads `GET /api/v2/subtitles/providers/status`
    each time a menu opens, and only an answer hides the row: `enabled`
    false, a `state` other than `available`, or `allowed` false. Before
    the first answer, and after a failed read, the row shows, as tvOS's
    `SubtitleProvidersStore` does. An answer of no that arrives while the
    panel sits on its language list replaces the list with "Subtitle
    search is not set up on this server." and Back.
  - The panel opens over the Subtitles menu, which stays open but hidden: a
    900 by 780 px glass panel centred over the video dimmed to 45%, radius
    28 with a 1 px white 18% outline, padding 34 by 28. The title "Search
    Subtitles" is 30 px SemiBold, the line under it 17 px at white 65%,
    and a hint at the foot 17 px at 55%. Rows are the menus' track rows (72 px, name over details), section names are 14 px
    SemiBold uppercase at 50%, and lines of copy 22 px. The rows scroll to
    keep focus in view.
  - Languages: "Choose a language to find subtitles for this video." The
    profile's subtitle language for the title (the watch projection's
    `effective_subtitle_language`, else `playback.subtitle_language`)
    leads under PREFERRED LANGUAGE, marked Preferred; then ALL LANGUAGES,
    the 43 languages the client names, by name. Focus opens on the
    preferred language. There is no query text: the server searches by
    the file.
  - OK on a language is the search (`POST /api/v2/subtitles/search` with
    the playing file's `effective_media_file_id` and that one language;
    60 s timeout). Meanwhile "Finding subtitles in French", "Searching
    providers…", "This can take up to half a minute.", and Cancel.
  - Results, in the server's order, under "French · 12 results": the
    release name ("Untitled release" without one) over "88% match ·
    French · 1234 downloads · HI · SRT", with the provider's name at the
    right (OpenSubtitles, SubDL, Subsource, else as the server names it).
    The server's warning shows first, in amber. With none: "No subtitles
    found for French." and Choose another language. The hint says "Select
    a subtitle to download and use it".
  - OK on a result sends `POST /api/v2/subtitles/download` once, echoing
    the result. Its row says "Adding subtitle…" at the right, the others
    dim and take no focus, and Back does nothing until it settles. A
    stored subtitle is brought into playback (section 9.7); once its plan
    selects it, with Roku's captions On, the panel and the menu close.
  - A refusal shows its message with Back: "Subtitle providers are busy.
    Try again in a minute." (429), "This server does not allow subtitle
    downloads here." (403), "That subtitle is no longer available. Try
    another result." (404), else "Couldn't add that subtitle. Try another
    result." A failed search shows "Subtitle search could not finish. Try
    again." or the busy message, with Try Again and Back.
  - A subtitle stored but not brought into playback says "The subtitle
    was saved but couldn't be turned on now. It will be available the next
    time you play this video."; one listed but not selected (the choice
    refused) says "The subtitle was saved but couldn't be turned on.
    Choose it under Tracks in Subtitles."; a download with no usable answer (a
    timeout, a lost connection, a gateway's error) says "Silo couldn't
    confirm the download. If it was saved, it will be available the next
    time you play this video." Either result is not sent again while the
    panel stays open; choosing it shows the message again.
  - Back from results, a failure, or a search returns to the languages
    (a search in flight is cancelled); from the languages it returns to
    the Subtitles menu on the Search Subtitles… row. Anything that closes
    the menu closes the panel; a download on its way still completes, and its
    subtitle is still brought in. A search or its results for a file that
    no longer plays (playback moved to another version) give way to the
    languages, so a result is only ever downloaded for the file it was
    found for.
- **Back, first match wins:** cancel a seek or scrub; dismiss the timed
  skip pill, Skip Intro's first, then the segment pill (Skip Recap or Skip
  Credits), and do nothing else (assumption AG-661); from Up Next, Keep
  Watching (tvOS); step Search Subtitles back to its languages, then close
  it; close a menu's picker, then the page a row opened, then the menu;
  hide the controls while playing; otherwise stop and exit. A pill that came back without its timer
  takes no Back.
- **Skip pills.**
  - The profile chooses never, ask, or always for intros (default ask).
  - Over a film or an episode a pill stands in the corner, at the end of the
    row of buttons (section 5.7's controls), and Right from the buttons
    reaches it. The places below are a TV channel's.
  - Skip Intro is a 72 px pill at the bottom right: right edge 1760, bottom
    156 px from the screen's bottom, or 460 px while the controls show. Its
    label is 28 px SemiBold at 62%. At rest it is black 65% with a 2 px white
    25% border; lit, it is white with a 3 px white border, scaled 1.06. A fill
    grows from left to right over 10 s and pauses while playback is paused.
  - Always skips, then shows "Intro skipped" in 22 px at 72% above a Watch
    Intro pill for 10 s.
  - Recaps and credits share tvOS's segment pill (76 px, compact): "Skip
    Recap" while playback is inside a recap, "Skip Credits" inside credits,
    Skip Recap first if both apply. Recaps are skipped automatically when
    the profile's `playback.auto_skip_recap` is on (D10), credits when
    `playback.auto_skip_credits` is on (default off); a range skipped
    automatically is not skipped again, and offers no pill, when the
    viewer seeks back into it. Where ranges overlap and more than one skips
    automatically (Always's intro among them), playback lands past every
    one of them. Keep Watching's replay of the end is a new
    session that carries only the credits range skipped last, which it
    plays without a pill; an earlier range it plays through is skipped or
    offered again.
  - Every skip pill follows silo-server's intro-skip design (its `ask`
    table and "Recap and credits pills"), whatever
    `playback.intro_skip_mode` says for the segment pill: entering a range
    once the title has played its first frame shows the pill with a 10 s
    timer, which counts only while playing (a rebuffer keeps it running for
    1.5 s). OK with the controls hidden, or on the focused pill, takes its
    action in one press; Back dismisses it without seeking. Either resolves
    the range for the title. When the timer runs out the pill goes, the
    range keeps playing unresolved, and OK shows the controls again. A seek
    out of the range takes the pill down; a seek back into an unresolved
    one starts a full timer. The segment pill's timer is a white fill
    growing from the left over its capsule, at 16% at rest, and lit, white
    over a fill of white 70%.
  - While the controls show, with no menu open or seek being chosen, a
    pill whose timer ran out comes back without one, above the scrubber. It
    takes no focus, so the controls still open on the scrubber; Up reaches
    it, OK on it takes its action, and it goes when the controls hide. A
    timer that runs out with the controls already up leaves the pill there
    in the same way, and focus moves to the scrubber.
  - A timed pill that appears while the controls show takes focus, unless a
    seek is being chosen or a panel is open. One pill is actionable at a
    time, intro first: the segment pill waits while Skip Intro shows and
    starts its full timer when it first shows, and Skip Credits waits in
    the same way while Skip Recap shows. A segment pill that has shown
    hides while Skip Intro's pill shows, timed or back with the controls,
    its timer held, and comes back with the time it had left; one whose
    timer ran out comes back only without a timer, with the controls, while
    no Skip Intro pill shows. Up Next's panel hides every pill and holds its
    timer. In a Watch Party only a member who may seek
    sees a skip pill, which follows the room as that changes. A skip pill,
    timed or returned, holds the buffering card back while it shows.
  - Skip Credits seeks to the end of the credits. Credits that run to the
    end of the file (ending within 0.5 s of the runtime, or past it) open
    Up Next instead, as tvOS does: the credits keep playing in Up Next's
    video box, its countdown is 10 seconds, and the title counts as
    finished (section 5.6) while playback stays in those credits, after
    Keep Watching too, when no pill comes back for them. With nothing for
    Up Next to show, the skip seeks to the end, and the end opens Up Next
    as Finished.
  - As on Android TV, Watch Intro (which seeks back to the start) and Watch
    Intro's 10 seconds running out settle an intro range for good too. A
    skip is a seek like any other (local or `seek_reanchor`).
- **Up Next**, as tvOS's Next Up screen. It opens for movies and episodes
  alike, inside the last `playback.next_up_prompt_seconds` of the runtime
  (default 30, 0 for never), whenever it has something to show; a resume or a
  seek into that window opens it too. It does not open at the credits marker,
  only when Skip Credits skips credits that run to the end (above).
  It offers an episode's next episode; with none (a movie, a series finale),
  the first On Deck item is the pick instead, unless the next-episode lookup
  failed. An On Deck pick never counts down or plays by itself: it waits for
  Play Next Up, and the end reads "Up Next" over it rather than "Playing Next".
  Only the series' next episode, or a shuffle's pick, autoplays, as on
  Android TV and in the Apple apps. The countdown is the runtime left, its
  ring counting from the prompt window: it stops while paused, and the pick
  starts as it reaches the end. A seek to the end starts the pick once the
  seek lands or the video ends. A seek the viewer makes while it shows, spoken or from a phone
  (the remote's keys are the panel's), is Keep Watching first, so no
  countdown, over skipped credits included, starts the next item after it;
  after the end such a seek plays the title again from there. The video's
  end always opens Up Next, as "Playing Next" ("Up Next" over an On Deck
  pick), or as "Finished" with "End of playback" and why
  there is nothing to play; an end with Up Next already counting starts the
  pick at once, and otherwise a 10 second countdown runs. While the
  next-episode lookup runs, the panel says "Finding the next episode". The
  controls' Up Next button opens it with no countdown until 100 seconds are
  left, then one from 100. Its Back pill leaves the player, as on tvOS and
  Android TV. Keep Watching, and the remote's Back key, close it until
  playback leaves the prompt window (a seek back), and turn the countdown
  off for that opening; after the end they play the last 10 seconds again
  (the key leaves the player instead when there is nothing to play), which
  stay dismissed while inside the window, so with the default window the end
  that follows opens without a countdown (a window under 10 seconds starts
  the replay outside it, and entering it counts down again, as on tvOS).
  An early end, where the video stops more than 8 seconds and 1.5% short of
  the file's duration (the plan's `source.duration_seconds`; never the
  catalog runtime) because the source stopped delivering, opens Up Next the same
  way but starts nothing, and the item is not finished. Keep Watching and
  the remote's Back key then start the item again where it stopped, at most
  10 seconds before its end, even with nothing to play (the Back pill still
  leaves the player); a restart short of the prompt
  window counts down at the real end, even with the window at 0, unless
  the viewer had turned the countdown off before the source stopped (as on
  tvOS after Silo-Server/silo-apple#765). A video that
  finishes before it plays from a seek's target counts as stopped at that
  target, whatever position Roku reports.
  Play/Pause is Play Next Up.
  Auto-play needs the profile's `playback.auto_play_next`, Roku's autoplay
  setting, and the panel's toggle, which writes `playback.auto_play_next`
  for this device and starts or stops the countdown at once. The next item
  starts where its watch state resumes, in the same player, so Back from it
  returns to the page the first item was played from, which then selects
  the last episode of that series played (section 5.6). On Deck is the
  profile's Home sections Continue Watching, In Progress, and Next Up, in
  server order, without the playing item, its series, or a repeat, up to 12;
  its row shows all of them but the pick, as Home's landscape cards with
  their progress (episodes with their own still), and OK on a card plays it
  as the viewer's own start. Layout:
  - a 1560 px column centred on the screen, its top at y 112;
  - the video in a 760×428 box at x 180, with radius 8 and a 1 px white 16%
    outline;
  - the panel at x 980, 760 px wide, centred vertically against the video.
    Top to bottom:
    - "UP NEXT" or "PLAYING NEXT" ("MORE TO WATCH" or "FINISHED" with
      nothing to play), 18 px SemiBold at 52%;
    - the series title, 34 px Bold;
    - "S1:E2" at 62% followed by the episode title, 25 px SemiBold, on one
      line (two at most); a movie's title alone, 34 px Bold;
    - the air date · runtime, 19 px Medium at 46% (an On Deck pick's
      runtime alone, as tvOS has no air date for it);
    - the overview, 22 px Regular at 58%, three lines, 620 px wide;
    - Play Next Up, a 76 px pill at least 260 px wide at rest and 360 px
      focused, wider where its label needs 40 px each side (English
      included at rest), with a 58 px countdown ring (3 px) 56 px to its
      right;
    - 18 px below: Keep Watching (330 px, or its label with 40 px each side
      where a translation needs more) and Back (200 px), 20 px apart;
    - 22 px below: the toggle "Auto-play is On/Off", text only, 19 px
      SemiBold at 54% (92% with a 1.5 px outline when focused).
    - With nothing to play, "Almost finished" or "End of playback" (42 px
      Bold) and its reason (22 px Medium at 62%, 560 px wide) in place of
      the metadata, and no Play Next Up or toggle; while the lookup runs, a
      spinner and "Finding the next episode" (42 px SemiBold).
  - 34 px under the taller of the video and the panel, the On Deck row: its
    header at x 180, tvOS's play.circle.fill (32 px) 14 px before "On Deck"
    (36 px SemiBold), then 44 px to Home's 360×200 landscape cards, 40 px
    apart, four across the column; focus moves across them and the strip
    scrolls past the fourth or the first, and home when focus leaves. With
    focus in the row, the screen moves up until its captions clear the safe
    area, the video's box with it. Each row of buttons is entered at its
    first button. Down from the buttons goes to the toggle, then the row; Up
    from the row to the toggle, else the first button; Up from the toggle
    to Play Next Up.
  - The rest of the screen is black (5.9).
- **Shuffle in the player**, as tvOS's `PlayerViewModel` plays one
  (`PlayerShuffleState`). The player entry of a shuffle names it, and every
  item it plays belongs to it until the viewer leaves the shuffle; each
  plays from its beginning. In place of the next episode, Up Next offers
  the shuffle's next item, through the same panel, countdown, and start
  of the next item as any title; On Deck still shows in its row but never
  becomes the pick, and OK on one of its cards leaves the shuffle (the
  server deletes a shuffle left this way). After the first plan, and
  each time the panel opens, the player reads the shuffle again
  (`GET /api/v2/shuffles/{id}`): the server may replace a pick that can no
  longer play, and 409 means nothing can, which shows "More To Watch" or
  "Finished" with "Nothing else in this shuffle can play." An item counts
  as played at its first frame.
  - The panel adds, above the eyebrow, a 36 px white 10% capsule reading
    "Shuffling Movies" ("Shuffling Title · Season 1" for a season) at
    78%; the eyebrow reads "UP NEXT AT RANDOM" with a pick and while one
    loads ("Picking at random"); Pick Another, a 330 px pill (Keep
    Watching's resting width, as on tvOS), alone on a row 18 px under Play
    Next Up and its ring, with Keep Watching and Back 18 px under it, as
    on tvOS and Android TV; and Stop shuffling, the toggle's
    style, 12 px after the toggle. Down goes from Play Next Up to Pick
    Another, then to Keep Watching, and Up back; Left and Right on Pick
    Another do nothing. Up and Down skip Pick Another while it is
    disabled. A movie pick shows its release
    date and runtime as an episode shows its air date and runtime.
  - Play Next Up, the countdown, Play/Pause, and the phone's next-item command
    first send `POST /api/v2/shuffles/{id}/advance` with the item that
    played, then start the shuffle's new current item; Play Next Up and Pick
    Another are dimmed and do nothing until it answers. A failed advance
    leaves the panel open without a countdown and says "Couldn't continue
    the shuffle." (nothing for 409). Keep Watching or Back while it is out,
    from the panel or the remote's Back key, or a seek or scan from the
    phone or voice, gives it up, and its late answer starts nothing.
    Auto-play next turned while it is out holds: the pick starts with the
    viewer's choice, and a failed advance opens the panel with it.
  - Pick Another (`POST /api/v2/shuffles/{id}/skip` with the pick shown)
    stops the countdown until the answer, which starts it over with the
    new pick; a failure says "Couldn't pick another." and keeps the pick.
    While it is out, Pick Another stays lit and a repeat press does
    nothing, and Play Next Up or Play/Pause still advances, giving it up (tvOS
    disables Play Next Up only for an advance, `isStartingNextUp`).
  - A failed action's line (white 70%) sits 12 px under Keep Watching and
    Back, above the toggle, where tvOS puts `shuffleActionErrorText`.
  - Stop shuffling sends `DELETE /api/v2/shuffles/{id}` without waiting and
    closes the player. A shuffle's pages are not told which episode
    played: Back returns to the page the shuffle started from as it was.
  - One shuffle request is out at a time: an advance or Pick Another
    replaces the one before and any read, and an answer counts only while
    it is the one out and names the same shuffle.
- **Resume.** The player never asks whether to resume. The detail page's
  Resume and Start Over buttons decide. Resume starts 7 seconds before the
  saved position, the default of the device-local
  `player.resume_rewind_seconds` setting. The start reads the saved position
  by the rule the detail page's Resume shows (section 5.6), played or not,
  and sends it as `start_position`; Play on a saved position of 30 seconds or
  less starts there too, as both existing apps do. With no saved position, or
  one within 5 seconds of the end, the start omits `start_position`.
- **Starts on a copy remux.** Roku treats a copy remux's playlist
  that is still growing (`EVENT`, no `ENDLIST`) as live and ignores its
  `#EXT-X-START`. It joins at the start of the segment holding the smaller
  of two points: the listed duration less a hold-back (18 s, or three
  target durations when that is longer), and about 10 to 12 s. It never
  seeks below where it joined for the load's life. The server's FFmpeg
  copies far faster than real time, so when Roku first reads the playlist
  it already lists a minute or more, and Roku joins 8 to 10 s in. (Spike
  A1 on a Roku Ultra, 2 s segments; spike A5, 6 s segments under target
  durations of 6 and 10 s; hardware runs 8 to 10; W0-2 on the Streaming
  Stick, 27 of 28 reanchors 4 to 8 s late. The hold-back and the cap are
  fitted to those points; Roku does not document them.) So a start at 0 on
  a growing copy remux plays from up to about 10 s in, and the viewer
  misses those seconds. Neither a seek back nor a reanchor recovers them:
  a reanchor restarts the stream at 0, and the new FFmpeg races ahead the
  same way. This is interim, until the server serves copy remuxes a
  complete playlist (`VOD`, `ENDLIST`, every segment listed), which Roku
  starts at segment 0 (spike A5).

  Roku does honour a `PlayStart` of 10 s or more at its segment once the
  playlist reaches past it. So a `seek_reanchor` on a growing copy remux
  to a target of 10 s or more asks for its stream 10 s before the target,
  starts the load at the target, and assigns the content 1.5 s after the
  plan's answer with the node stopped (W0-2 again: 14 of 14 within 1.06 s
  of the target, the segment's start at or before it). The join cap holds
  for any segment length (A5), so a lead-in load Roku joins without
  honouring its `PlayStart` lands at most about 2 s past the target. A
  `seek_reanchor` to a target under 10 s asks for its stream from 0 and
  starts the load at the target, without the hold. Roku ignores that
  `PlayStart` and joins up to about 10 s in, past the target, and holding
  would only lengthen the playlist at its first read. The stream from 0
  is still the lowest join available: a stream started at the target
  would be joined up to 10 s past it. A `seek_reanchor` to 0 starts the
  load at 0.

  **Complete copy playlists.** The server reports `can_seek_anywhere` for
  a complete copy from the start. A resume has a seek window from the
  stream origin to the playlist end. When another track outlasts the video
  by more than a segment, a copy from the start has a window from zero to
  the playlist end. Roku seeks locally inside the window and asks for the
  exact target outside it. It corrects late starts with a local seek.
  Watch Party uses corrections in place only for unrestricted copies
  (watch-party.md section 7.5).

  An older server or a copy without a plan leaves the window end out and
  sets `can_seek_anywhere` to false. The current playlist determines
  whether Roku asks for a lead-in. If the new playlist is complete, Roku
  skips the hold. If it grows, Roku still checks for a late start.

  When Roku starts a growing copy remux's start or reload more than 3
  seconds past its start, the player reanchors there with the lead-in,
  once, when the start is 10 s or more in. On a growing copy remux whose
  start is under 10 s, a lead-in load's included, it logs the late start
  and plays on, with no reanchor and no seek back, since neither can land.
  The one exception is a load whose stream starts past 0 and that plays
  more than 3 s past 10 s, such as a resume 8 s in on a stream from its 8
  s keyframe that Roku joined 8 s in, at 16 s: it reanchors once, and the
  stream from 0 lands about 10 s in. Another HLS load is sought back there
  once, and a lead-in load Roku opened more than 3 seconds short of its
  start is sought forward to it once. Each seek logs whether it landed
  within 3 seconds of the start, from the first position once the node
  plays again after the seek's rebuffering, or 3 seconds after the seek
  (Roku reports position 0 while it rebuffers, run 10). These seeks are
  not the viewer's: playback does not count as seeking meanwhile, and a
  seek the viewer makes replaces them. Roku does not honour `#EXT-X-START`
  on a growing playlist (A1), so the complete playlist is the server's
  fix. A Watch Party's correction reload on a growing copy remux asks for
  no lead-in and checks no start: it aims ahead of the room and holds
  wherever Roku opens it (watch-party.md section 7.5), since on production
  the lead-in opened at the stream's origin (section 9.6).
- **Waiting and errors.** The spinner shows while the player buffers, and
  the Reconnecting card while recovery (section 9.6) runs. A failure shows,
  centred, a 40 px warning triangle in `#B00020`, the message in 26 px
  Regular, then buttons 16 px apart, 62 px tall with 28 px SemiBold labels:
  Retry ("Try again" when the connection was lost), "Try Anyway" when the
  server can't be reached (no answer, or a gateway's `502`, `503`, or `504`:
  a reverse proxy in front of a stopped server), and Go Back. There, as on
  Android TV, Retry first checks the server (`GET /api/v2/system/info`) and
  keeps the message while it is still unreachable, and Try Anyway starts a
  new attempt at once. A failure that can't be retried shows Go Back only.

### 5.8 Loading, empty, and error states

Each screen's loading state:

- Home: an empty page that takes focus, as on tvOS.
- Detail: opens at once with the opening card's backdrop, logo or title,
  metadata, and synopsis. Placeholder blocks (white 10%) stand in for the
  actions and the rail until the page loads.
- Library Recommended and Browse: a centred 128 px spinner, which never traps
  focus. tvOS draws skeletons here (5.9).

A screen-level error shows a centred stack: a 48 px warning triangle in
`#B00020`, the message title in 36 px SemiBold 48 px below it, the message in
26 px at 60% 48 px below that, and Try Again 64 px under the message. Empty
states use a 28 px SemiBold title 12 px over a 22 px line at 60%. Screens draw
both with `StatusView`'s `kind` (`"error"` or `"empty"`). A Home or library
row that fails to load is left out, as Android TV does, and the other rows
stay usable.

### 5.8.1 Settings

Settings opens from the avatar menu. It follows the shared **Theatre Glass &
Inline Controls** TV specification (`TVSettingsView` on tvOS,
`SettingsSplitLayout` on Android TV, and Roku): a uniform 6-category left rail
with the active profile switcher at top, `General`, `Appearance`, `Playback`,
`Subtitles`, `Account & Server`, `Support & About`, `Sign Out` at the bottom,
and the app version; the right pane shows the selected category. Entry focuses
General. Up/Down changes the rail selection or the focused setting; Right/OK
enters the pane; Left/Back returns to the rail; Back from the rail restores
the originating avatar. Profile and server actions reuse the existing screens,
and Sign Out reuses its confirmation. Boolean rows render an inline `#30D158`
switch at the trailing edge and toggle immediately in place when OK is pressed
rather than opening a modal On/Off picker. Non-boolean pickers open centered
over a dimmed screen with the current value selected; Back dismisses without
saving. Audio Guide announces the focused label, value (or On/Off switch
state), and contextual caption. Lists keep only a bounded window visible.

At 1920×1080, the canvas is `#060608` with a subtle top ambient wash tinted by
the active profile's avatar colour. A translucent glass rail spans x=0..612
with a 1 px hairline divider, rail rows 486 px wide from x=108, and detail
rows 1200 px wide from x=622. The page title is 48 px Bold. The rail's profile
row sits on a glass card with a 68 px avatar, the name (27 px SemiBold), the
server's host (22 px), and a chevron; each category shows an icon, its name
(27 px Medium), and a one-line subtitle (21 px); Sign Out has an icon. The
pane header puts the category's icon in a 72 px translucent glass tile beside
its title (42 px Bold) and subtitle. Rows are 28 px Regular with values 26 px
Regular; at rest each sits on a Theatre Glass card (white 4.5% fill, 1 px
white 7%–11% specular border, radius 14), boolean rows show On or Off beside the switch
(`#30D158` when on, `#39393D` when off on dark rows, `#52525B` dark neutral
when off on white focus), and rows that open a picker or overlay end in a
chevron. Section headers are 22 px SemiBold. Focus fills the row with `#FFFFFF`
and `#060608` ink (or destructive red with white ink for Sign Out and Reset
playback); the selected rail category retains a translucent fill with a left
white accent bar while focus is in the pane. Help below the detail list
wraps to three lines at 24 px. Audio Guide reads each category and its
description, or the row title, value, Custom badge when present, and help. The
glyphs, inline switches, glass row 9-patch, and ambient wash are generated by
`scripts/settings-art.py`. The existing option-list component is centered for
Settings and retains its seven-row scrolling window.

- **General** (*App, languages, and features*): under Startup, Profile
  Selection (section 5.4), with Automatic, Every Time, After 1 Hour, and After
  12 Hours, kept on this Roku and available even when the server's settings
  fail to load. Then, under Languages: App language (`ui.app_language`,
  written for the profile after clearing this Roku's own `profile_device`
  value, where the server's contract lists it; `"Menus and buttons for this
  profile."`) with "Match device" (no value) and each language the package has
  translations for, named in its own script, preserving any unshipped stored
  tag; and Metadata Language (`catalog.metadata_language`, written for the
  profile, shown whenever the server's settings contract supports it rather
  than gated on AI-only translation; `"Titles, descriptions, and artwork when
  available."`), with "Library default" (no value) and the contract's
  suggested languages. After a Metadata Language change Home reads its rows
  again the next time it shows.
- **Appearance** (*Home, cards, and title pages*): under Title Pages, Show
  Title Art (`ui.title_art`) and Apply to all devices. Show Title Art writes
  to this Roku unless the effective source is the profile. Turning on Apply to
  all devices saves the current choice to the profile. Turning it off saves
  the current choice to this Roku before clearing the profile row.
  Theme music (single combined picker `Off | Once |
  Loop`, shown when the server offers theme music via
  `GET /api/v2/catalog/themes/capabilities`; `"Play a show’s theme while
  viewing its page."`, reading `ui.theme_music_enabled` and
  `ui.theme_music_loop` with `!enabled` always reading as `Off`, and writing
  both keys in order for `Once` (`enabled=true`, `loop=false`) and `Loop`
  (`enabled=true`, `loop=true`) or `enabled=false` for `Off` at
  `profile_device`); and episode spoiler switches Blur unwatched episode
  images (`catalog.hide_unwatched_episode_images`) and Hide unwatched episode
  descriptions (`catalog.hide_unwatched_episode_overviews`), both inline
  switches at `profile` scope (`"Hides spoilers until you start an episode."`).
- **Playback** (*Quality, audio, and episodes*): under Video quality,
  Resolution (`playback.preferred_quality`), Maximum Bitrate
  (`playback.max_bitrate_kbps`), Lower Quality When Buffering
  (`playback.buffering_quality_mode`, where the server's contract lists it),
  and where the server offers them, the learned buffering limit with Reset
  (hidden in Never) and Connection Speed where OK runs Test speed
  (`docs/buffering-quality.md` section 5.5). Under Audio & episodes: Audio
  Language (`playback.audio_language`), Next episode (single combined picker
  `Auto-play | Ask | Off`, where `Off` is gated on server manifest revision 33+
  `playback.next_up_enabled`; `Auto-play` writes `next_up_enabled=true` and
  `auto_play_next=true`, `Ask` writes `next_up_enabled=true` and
  `auto_play_next=false`, and `Off` writes `next_up_enabled=false`;
  `"What happens when an episode ends."`), Skip Intros
  (`playback.intro_skip_mode`), Auto-Skip Recaps (`playback.auto_skip_recap`,
  inline switch), and Skip Credits (`playback.auto_skip_credits`, inline
  switch). Under Video: Skip Back (`player.video_skip_back_seconds`) and Skip
  Forward (`player.video_skip_forward_seconds`). Under Video quality, where the
  profile has Live TV: Live TV buffer
  (`tv.live_buffer_seconds`: Server default, Automatic, 5 or 10 seconds extra),
  which shows where the profile may watch live channels and the TV capability
  names the server's default (`live_buffer_default_seconds`). Under Virtual
  Channels: Channel logos on
  screen (`tv.on_screen_logos`, inline switch), which writes at `profile` scope
  first and then clears any value another client set for this Roku (which
  applies until cleared); and, while that switch is on, Logo brightness in HDR
  (Off, 20% to 100%, 60% by default), stored on this Roku for each profile
  (`source/tv/prefs.bs`) because the right level depends on the screen. Reset
  playback also restores both logo rows. These rows follow changes to the
  profile's access while Settings is open: removed rows disappear at once,
  and focus stays on its row or moves to the next one. Overridden Playback
  `profile_device` rows show a quiet `Custom` badge beside their value or
  switch; when any Playback device override exists, a scoped **Reset playback
  for this device** row appears at the bottom (`"Use your profile’s playback
  defaults here."`) and, after confirmation, deletes only Playback
  `profile_device` overrides without touching subtitles or unrelated device
  preferences.
- **Subtitles** (*Tracks and caption style*): under Subtitle Tracks, Behavior
  (`playback.subtitle_mode`), Language (`playback.subtitle_language`), Fallback
  subtitle language (`playback.subtitle_fallback_language`, only where the
  server's settings contract lists it), and
  Show Forced Subtitles (`playback.show_forced_subtitles`, inline switch).
  While the behavior in effect, from any scope, is Off, Language and Fallback
  are disabled; Fallback also while no preferred language applies. A disabled
  row keeps its place and its value, which nothing clears, dimmed to 40%, and
  Up and Down pass over it. Behavior takes the first focus, and has it when a
  focused language row is disabled with no usable one above. All
  four write at `profile` scope first and automatically clear (`DELETE`) any
  stale `profile_device` override only after the profile write succeeds, while
  leaving series and library exceptions untouched. Choosing Always on while no
  subtitle language applies, from any scope, opens the Language row's list
  under "Choose a subtitle language", without None. Choosing one saves the
  language and Always on in one request (`PUT /api/v2/settings/values/batch`),
  which stores both or neither; closing the list changes nothing. Focus returns
  to Behavior either way. A server that answers without
  `supports_batched_writes` saves Always on alone; until it answers, the list
  still opens. While Behavior is Auto or Always on and no subtitle language
  applies, a note under Language reads "Choose a preferred subtitle language. Without one,
  only forced subtitles can appear.", and is read out with that row. Below the tracks, a quiet
  non-interactive note reads `"Follows
  Roku Settings › Accessibility › Captions."`.
- **Account & Server** (*Servers, accounts, and sign-in*): active server info
  and saved servers with their accounts, Add an account, Rename Server, Remove
  Server, Change server (opening Servers & accounts), and Add a server; app
  version stays visible in the rail. No server administration controls.
- **Support & About** (*Diagnostics, version, and legal*): Diagnostics
  (section 11.1) plus About. Adults see Send Diagnostics Now under Report,
  whose OK asks first with the consent notice (Cancel, Send), and whose value
  is "Sending…", "Sent: SILO-XXXXXXXX", "Couldn't send", or, with nothing
  under way, "Includes the last crash" when the last launch ended in one.
  Delete Sent Reports under Sent Reports ("2 sent" or "None") stays
  independently visible and functional for every profile (including child and
  borrowed profiles) whenever reports can be deleted. Under About (always
  accessible to every profile): Version, Privacy Policy (opening a QR code
  overlay for `https://siloserver.org/privacy`), and Acknowledgements (opening
  a scrollable overlay of third-party service credits and open-source
  licenses). Android TV's destination choice, debug-logging switch, timed
  capture, and per-report review are not offered: Roku reports go only to Silo
  Diagnostics, its log always holds every level, and a report is short enough
  to send whole.

Platform differences: Roku exposes only controls already consumed by its
player and shell. It does not expose Apple/Android decoder switches, caches,
poster/layout customization, subtitle appearance, or other unsupported
features. Settings apply to subsequent playback sessions; title art updates
existing heroes immediately. Roku's three-consecutive-episode limit stays
fixed.

### 5.9 Roku differences

Each row is a place Roku differs from tvOS (or, where tvOS is silent, from
Android TV, named), with its reason. A reason that reads "To build: WPn"
marks a place where sections 5.1–5.8 already describe the tvOS target
(decisions AG-222) and the client does not match it yet: the row describes
Roku as it is, and the work package that builds the change deletes the row.

| tvOS (or as named) | Roku | Reason |
| --- | --- | --- |
| Servers found on the network or the tailnet are listed under "No phone nearby?", above Enter server address | Enter server address alone | Discovery deferred (section 3.3); a Roku cannot join a tailnet |
| A server reached through a network identity provider (Tailscale) offers "Continue as {owner}" | Not offered | A Roku cannot join a tailnet, so no provider can name its owner |
| Auto with no port also tries `http://{host}:8090`, the stock compose port | HTTPS, then HTTP on the typed port once the viewer agrees | Each plain-HTTP attempt asks "Connect without encryption?" first (below); a silent extra HTTP probe would skip that |
| "Type on your phone": a keyboard notification appears on nearby iPhones and iPads | The same title over the Roku mobile app's keyboard | Roku's phone keyboard is its mobile app's |
| A code approved on a phone shows "Signed in as {account}" for a second before the profiles | The profiles open as soon as the session is installed, as after a password sign-in | The session's change moves the app on (section 6.2); a held navigation would be a second path into the picker |
| A failed password sign-in shakes the fields | The error line alone | Roku `Group` animations would add a frame-time cost to the form for one cue |
| The code is 72 pt Bold monospaced, its slashed zero apart from O | 72 px SemiBold tabular Inter, two spaces between its groups; letter codes from older servers in Bold | No monospaced face ships (the Version menu row below) |
| The spinner is the system's spokes | The packaged arc spinner (section 5.8) | No system spinner on Roku |
| Choosing HTTP, or typing `http://`, connects without asking | "Connect without encryption?" asks first | Plain HTTP always asks on Roku (row below) |
| The Companion screen's consent and unreachable steps say nothing more | An `http` address adds "This connection isn't encrypted."; an alternate adds "{server} also answers at {alternate}." | `companion-pairing.md` section 5: the Roku reads both before its consent or choice |
| The pairing screens have no exit command; their buttons end them | Back denies at consent, closes a failure, and cancels the other steps | Back returns from every screen on Roku (criterion 4.6) |
| The TV's remote-control standby screen takes over while a phone is connected | No Connect a Phone entry is exposed in the avatar menu; the pairing route remains implemented. A phone connecting shows "<phone> connected" for four seconds and nothing else changes | The avatar menu omits the pairing entry for the first release. Roku apps cannot be opened by a phone (no ECP from phone apps), so there is nothing to stand by for; `docs/silocontrol.md` section 4 (every build since decision D-7) |
| A phone's profile handoff shows a "Playing as" card for six seconds | The player's notice card says "Playing as <profile> · From <phone>" for four seconds | The notice card is the player's one non-focusable card; `docs/silocontrol.md` section 4.2 |
| The sign-in screens offer phone sign-in over TLS (`_silopair._tcp`), and a phone on the sign-in screen approves the code it already shows | A phone push opens the Companion screen over the server or sign-in screen, drawn as tvOS's pairing screens (chip, copy, and card for each stage); on the sign-in screen it shows the code that screen polls, as tvOS does; the service is `_silopair-roku._tcp` over plain TCP | Roku has no TLS on listening sockets; `docs/companion-pairing.md` |
| A phone's setup ends on "You're all set" with Continue, which moves on after a short dwell (1.8 s) | "Signed in" after each account, then "You're all set" with Continue once the phone says done, closes, or sends no next push for ten seconds; it moves on at Continue or after 2 s, to the account's picker, or with several accounts to Change Account over the first one's. The Companion screen is put back on top of the picker or Home each sign-in opened, and a deep link that starts playback ends it at once | The session's change has already moved the app on (section 6.2), so the screen comes back over it for the dwell; timers count whole seconds (`docs/companion-pairing.md` section 5) |
| A phone's setup has no limit on the accounts it sends | The server screen advertises `lim` (8), and a push past it, or one the registry could not keep beside the session's sign-ins, gets `limit_reached` | The registry's 32 KB budget (section 7.5) would otherwise push out an account the same setup signed in (`docs/companion-pairing.md` section 3) |
| The sign-in screen advertises `login` to phones, adding an account included (companion multi-account design of 2026-11-04, section 2.2) | It advertises nothing and leaves out the "Have Silo on your phone?" hint; Change Account's Add server advertises `setup`, which takes any saved server again | The receiver recognises a sign-in by the session going from signed out to signed in; with an account open it cannot tell the screen's sign-in from that account (`docs/companion-pairing.md` section 3) |
| Calendar shows all seven days, an empty one titled at reduced opacity over "Nothing scheduled" | Only days with events have a row; the week strip's dots mark them, and the audio guide says "Nothing scheduled" on a day without | A `RowList` row needs a focusable item, and a placeholder card would take focus for nothing |
| An empty Calendar week offers the other two filters as buttons | The message alone; the filter is two presses up | The empty state has one button (section 5.8), and either filter is already on screen |
| The Calendar's filter is kept on the device | It is kept until the app closes | The registry keeps the session and Browse's choices (AG-382); a filter is one press to set again |
| The Calendar sends the device's IANA time zone | Roku's own zone name (`roDeviceInfo.GetTimeZone`, such as "US/Eastern" or "Europe/United Kingdom") mapped to its IANA zone; else a whole-hour `Etc/GMT` zone from the TV's offset; else none, which the server reads as UTC | Roku does not report IANA names (AG-400) |
| The For You menu lists Watchlist, Favorites, then Recommendations | Recommendations first, then Watchlist and Favorites | The owner's order (2026-10-28): the tab's own page leads its menu |
| Custom PIN keypad | Roku `DynamicPinPad` inside the same layout | Criterion 4.12 requires Roku keyboards for PINs |
| Platform or custom text fields | Roku dynamic keyboards, with voice entry | Criterion 4.12 for credentials; Roku's standard for search |
| tvOS's keyboard is full screen; Android TV's rises over the lower screen | A `DynamicKeyboard` panel covers the screen, with the address chips, Show/Hide, and Done below it | Roku sizes `DynamicKeyboard` itself; the panel keeps the text, voice entry, and shortcuts together |
| Sign-in opens a text field directly | Selecting an empty Username field invokes Roku's `ChannelStore` `getUserData` Request for Information (`email`, `signin` context) once; consent pre-fills the field and moves focus to Password, while declining or any repeat selection opens `DynamicKeyboard` directly | Roku Static Analysis blocks authenticated public apps without `getUserData` (RP 2.1 / RP 4.1 / Criterion 2.2) |
| The address keyboard has no shortcuts | Chips `https://`, `http://`, and `.com` under the keyboard (Android TV) | Typing a scheme on a Roku remote's keyboard is slow; the chips are one press each |
| "Connect without encryption?" appears once the HTTP address has answered (Android TV) | It appears before the first plain-HTTP request | The setup check stores a server as soon as it answers, so the viewer agrees first |
| "Connect without encryption?" is the system alert, with Connect first and highlighted (tvOS) | The app's own card (the sign-out dialog's) with Cancel and Connect side by side and Cancel highlighted; Back answers Cancel | Roku's stock dialog stacks the buttons and cannot be styled. Cancel is the safe default for a prompt about sending a password unencrypted |
| An older server is an inline error on address entry | A "Server update required" screen, whose Change server returns to the typed address | Section 7.1 |
| A server with neither password sign-in nor device sign-in offers only "Continue as" (network sign-in) | An explanation with Try again and Change server | No network sign-in on Roku (above) |
| "Open {name} automatically?" is an alert over the picker, before Home | A dialog over Home, once Home has rendered | Choosing a profile moves the app to Home at once (section 6.2), and Home's loading and `AppLaunchComplete` never wait for the answer (AG-574) |
| Time away runs from the moment Silo goes to the background, and a return to the foreground applies it | From the last use the app stamped (at a pick, then every five minutes under a timed choice), and from the last tick before a Roku player's suspend | Roku apps are closed rather than backgrounded, and give no notice when the viewer presses Home (AG-572) |
| An explicit Switch Profile marks the picker as required, so quitting on the picker never reopens the previous profile | Switch Profile keeps the open profile while the picker shows, and Back returns to it; quitting there reopens it under Automatic | Roku's Switch Profile pushes the picker over the open profile rather than closing it (section 5.3, AG-576) |
| Showing the picker this way forgets the one profile token tvOS keeps | It forgets every profile token the device keeps | Roku keeps tokens for several profiles of the login session (section 7.3), and any of them would open its profile without a PIN (AG-573) |
| A PIN lockout shows the server's text (Android TV) | The minutes left from `Retry-After`, as tvOS words them | Section 7.3 |
| The brand light drifts slowly | A still image of the same mesh at rest | Packaged art (section 5.4) costs no frame time on low-memory devices |
| Legacy SVG and emoji avatars | Roku shows the name’s initial when it cannot draw a legacy avatar. Farm PNGs and uploaded photos appear in the picker and menus. | Roku cannot draw SVG or colour emoji. |
| Add profile is always the picker's last tile | It shows only when the household has a primary profile (Android TV) | Only the primary profile may create profiles (section 7.3) |
| Create Profile is disabled until there is a name and a whole PIN | It stays enabled, and answers with tvOS's own alerts for what is missing | CapsuleButton has no disabled state, and the alerts say what to fix |
| New Profile's section captions are 13 pt, over a soft white glow | 19 px (Settings' section captions), on plain black | 13 px is hard to read across a room; the glow would be another packaged image |
| The PIN field types with the number pad | The Roku keyboard, its digits kept | Roku's keyboard; the field keeps four digits as tvOS does |
| The top bar's avatar and the avatar menu's header draw a profile without an image as its initial on white at 16–18% | The initial on the profile's colour, as on the picker | One avatar drawing from the picker to the shell keeps a profile's colour after the picker (parity review P-17) |
| Avatar images are round everywhere | Square on devices without OpenGL | `MaskGroup` does not clip there (implementation plan section 4.6) |
| The PIN screen's avatar is a near-black disc with the initial in `#EDEDED` | The profile's colour, as on the picker | One avatar drawing from the picker to the shell (parity review P-17) |
| The brand light changes stage for sign-in and for the profiles, and takes the server's accent or the colour of the profile being opened or PIN-checked | Setup, sign-in, and messages share one mesh, the picker and PIN another, without a server's or profile's colour | Each stage or colour would be another packaged image of about 60–80 KB |
| Inline errors lead with an exclamation mark, and the picker's buttons carry icons | Errors and the picker's buttons are text only | No icon art ships for them |
| The server card's mark can be the server's logo | The name's initial on the warm tile; over setup, the update screen's card shows the host just checked | The logo would be one more image per first-run screen |
| "This server isn't ready" marks its server card with a server glyph on a dark tile | The host's initial on the warm tile, as on sign-in | No icon art ships for it |
| First-run headlines and the picker's title are set 2 px and 1.6 px tighter than the font | Inter at its own spacing | Roku `Label` has no letter-spacing field |
| Compact buttons (the picker's buttons, PIN's Cancel, the address chips) are 57 px tall | 56 px, the top bar's tab capsule | Even heights scale to HD without half pixels, and the art is shared |
| Manage Servers has a trash button beside each server | A compact plain Remove beside each row, and Options (*) on the row | Roku has no trash icon art; Options is the remote's usual way to act on an item |
| Change Server always opens the server list | It opens the saved servers only when another server is saved, otherwise address entry | A list holding only the current server would add a step before typing a new address |
| The picker loads behind the wordmark, a spinner, and "Loading profiles…" on black | The 128 px spinner over the brand light | One spinner serves loading the list and reopening the last profile, so the screen does not change between them |
| A list that fails to load shows the error with Try Again only | The error with Try again, and Change server and Sign out pinned below | An account the server refuses (a password that must change) has no Try again; the buttons are its only way out |
| A profile that fails to open leaves the picker as it was | The account line shows the error in `#FF6961` until the next choice | Without it, OK on a profile would seem to do nothing |
| Try Again on an error state rests as a light pill (`#EDEDED` at 72%, black text) | The first-run button: glass at rest, `#EDEDED` when focused | Roku draws its own focus, and a light pill at rest would read as focused |
| A wash from three tints sampled from the backdrop (base, accent, shadow): on Home the base runs from full at the top right to 18% at the bottom left; on detail the base at 42% fills the whole page; the accent and shadow glow under the rows on both | The tints sampled from the backdrop's `backdrop_thumbhash` decoded at 12×12, not from its pixels. Where cards round their own corners (Roku OS 16 `Effect`, not the low tier), the base is flat at 42% on Home as on detail, with the accent and shadow glows. Elsewhere only the base, at 42%, fills the hero to y 287 and fades to black at Home's row band (y 596) and at the detail hero's foot (y 690); the rows sit on black. Without a ThumbHash the page stays black | BrightScript cannot read image pixels. A full-screen texture or shader gradient under the rows cost the Ultra 4850X about 10 fps of row scrolling (median 59.9 to 47–50), where a flat Rectangle costs none. Cards' rounded corners without an `Effect` are painted black by a 9-patch frame (plan section 4.6), so there the wash ends above the first cards (AG-253, AG-292, AG-317) |
| SF Pro, and SF Mono for small uppercase headers | Inter, as on Android TV | SF Pro and SF Mono cannot ship outside Apple platforms |
| Heavy and Black titles; the detail title in Black Compressed at 92 px | Inter Bold; the detail title at 84 px | Package size: four weights only, and Inter ships no compressed width at that weight |
| Letter-spaced small text (badge chips, uppercase headers) | Spacing approximated with hair spaces (`theme.tracked`) | Roku `Label` has no letter-spacing field |
| System fonts cover every script | Titles in scripts outside Latin, Greek, Cyrillic, and Vietnamese (for example CJK and Arabic) render as boxes, except in Japanese and Simplified Chinese, where the characters the interface itself uses draw | Neither the packaged Inter subset nor Roku's system font covers them, and a full CJK font does not fit the 4 MB package; a font the server serves for metadata is a later follow-up |
| Subtitles in every script draw in the player's own subtitle style | Roku draws captions, except Chinese, Japanese and Korean text tracks, which Silo draws in the Noto Sans CJK the server serves, in the size, colour and opacity Roku's caption settings give, in the shades Roku itself draws; its font, edge effect and window settings do not apply. On mute keeps Roku's own drawing, and so does a server without the font, where these tracks still draw as boxes | Roku's caption font has no such characters and takes no font from an app, and a full CJK font does not fit the 4 MB package (section 9.7) |
| The app follows the system language, and Arabic lays out right to left | Arabic is not offered; a profile or device set to Arabic gets the device's other language or English | Roku documents no right-to-left layout or Arabic shaping in SceneGraph, and every screen places its controls by fixed x positions |
| Korean and Traditional Chinese are interface languages | Neither is offered; a profile set to either, or a device reporting `zh-TW`, `zh-HK` or `zh-Hant`, gets the device's other language or English | Neither the Inter subset nor the Japanese and Simplified Chinese Noto subsets draw Hangul or Traditional characters, SceneGraph has no font fallback, and another CJK subset would cost package budget |
| One system font draws every language | Japanese and Simplified Chinese replace Inter everywhere with one weight of Noto Sans JP or SC, subset to the characters the interface uses (`scripts/subset-cjk-fonts.sh`) plus what Noto has of Latin-1, Latin Extended-A, and common symbols; Latin text in those languages draws in Noto, and Greek, Cyrillic, Vietnamese, and the accented letters Noto lacks show as boxes there; timecodes stay in Inter's tabular digits, and letter-spaced text is not spaced | SceneGraph has no font fallback, so a locale's font must cover all its text; package size allows one weight per language; Noto has no hair space |
| tvOS shows an in-app language picker in its settings (where it has one) | App language sits in General under Appearance, the manifest's category for it | tvOS has no App language row yet; revisit when it does |
| A new app language applies in place | Saving it rebuilds every screen, with Settings on top again, if Settings is still on top when the new value is read back, and otherwise applies at the next launch; a profile's first screen waits up to 3 seconds for its language, and an answer that comes later applies at the next launch | Screens copy their strings and fonts when they are built; a later rebuild would tear down a player a deep link or a phone opened, or a profile form or PIN entry |
| Large counts (a collection's size, a person's title count) group in the app language with the device's region, whatever that region's language | They group in the app language's own style (`i18n.groupedCount`), and in the device's regional style only when the device is set to Mexican Spanish or Canadian French. So Spanish chosen on a US English Roku shows "1284" and "12.345" where tvOS shows "1,284" and "12,345" | SceneGraph has no locale number formatter, so the rules are written out for the shipped languages and the locales Roku reports (`GetCurrentLocale`) |
| `pt-PT` and other Portuguese tags fall back to English where only `pt-BR` ships | Any Portuguese tag gets Português (Brasil) | Closer to the viewer's language than English; Roku's device list has no `pt-PT` of its own |
| Panels, buttons, cards, and the hero's title cast soft shadows, and a focused card's caption glows; focused controls change over 120 ms or more | Cards use a shadow 9-patch (5.2) and lift with the list's own focus animation; panels open with tvOS's 0.12 s fade; panels, buttons, and the title have no shadow, captions no glow; detail action circles animate width and label reveal on the normal tier (5.6), while the low tier snaps | Roku has no blur, and animations cost frames on 512 MB devices |
| Focused cards lift on every device, with a white outline at 70% | On the low tier, cards do not scale and the list draws its 9-patch ring (`#EDEDED`, opaque) in place of the outline | Plan section 4.6: frame rate on 512 MB and non-OpenGL devices |
| A focused card scales by one factor (1.05) about its centre | Each side grows by whole px, so the two axes differ slightly: a row's poster lifts to 184×278, Browse's to 274×410, Search's to 252×378, a landscape card or detail episode still to 378×210. The card and its outline scale about its top-left corner and move back by that lift (a landscape card 9 and 5 px), so their left and top edges are whole px exactly | At a fractional edge Roku drew the art a pixel past the 9-patch frame that rounds the corners, a white line down a lifted card's right edge (hardware run 26). Scaled about its centre, a float's 1.2 put the first Continue Watching card's left edge at x 43.99998, and Roku drew its progress bar, a Rectangle, from x 43, a tick left of the frame's corner (runs 26 and 27) |
| The focused top bar avatar scales to 1.05 inside its ring | It is redrawn at 60 px (1.034), one whole px larger on each side, and its ring art has a 2 px transparent margin | Scaled to 1.05, its 58 px circle's edges fell between pixels and Roku clipped the ring flat at its sides, where the circle met the image's edge |
| The detail Subtitles menu leads with the profile's subtitle language; the player's list with the watch projection's effective subtitle language | Both lead with the projection's `effective_subtitle_language`, so the detail menu and the player's subtitle track list show the same tracks in the same order and words. Each lists its own source, as on tvOS: the detail menu the version's tracks, the player the plan's inventory, so a sidecar only the plan names shows only in the player | The two lists disagreed on hardware run 27: the player listed the server's order and hid titles the detail menu showed. A detail pick is an ordinal into the projection's list, so the detail menu cannot offer a track the projection does not name |
| A subtitle's title shows unless it is a release name, a format, a flag, or its language | A title that is a subtitle file's name ("Title (1995).en.srt") is dropped too, on the detail menu and in the player | The server gives an untitled sidecar its file's name as its title and its inventory label (hardware run 6) |
| Avatar menu rows, and the detail page's More menu rows, have an icon before the label | Labels without icons; More's rows keep the Version menu's empty check column | No icon art ships for the menus; More reuses the Version menu (section 5.6) |
| The library list marks the current library with a check mark and gives each library and section an icon; the sort menu checks the current sort | The current library has the selected tab's white 14% fill, without icons; the current sort shows only its direction and arrow | The packaged Inter subset has no check mark, and no icon art ships |
| Switching tabs cross-fades the page over 200 ms while the top bar stays | The new page appears at once | Each root page draws its own top bar (one root page alive, plan sections 4.5 and 4.7), so fading the page would blink the bar |
| The hero's logo shows as soon as it is decoded | The logo loads once focus rests 150 ms on the card, with the backdrop; the text title shows until then | Decoding a logo for every card passed while scrolling churns texture memory on 512 MB devices |
| The hero's meta line shows the IMDb or TMDB mark before the score | The source's name as text ("IMDb 8.3") | No logo art ships for rating sources |
| Runtimes read "45m" and "1h 0m" | "45 min" and "1h", as Android TV writes them | The `catalog.` runtime strings serve Home, detail, and Up Next alike; a copy change of its own moves them |
| Card overlay text in the 800 weight (plate, band, `extrabold`, the HDR10 and ATMOS wordmarks) | Inter Bold (700) | Bold is the heaviest packaged weight |
| Card overlay badges letter-space their text, and the minimal and band looks blur a text shadow, as vibrant and plate blur a drop shadow | No letter-spacing; a text shadow is one copy of the text offset 1 px at 60% of the shadow's opacity, and a drop shadow the badge's shape in the shadow's colour in rings widening a pixel each across half the blur | `roBitmap` draws text whole (characters drawn one by one land unevenly) and has no blur |
| Card overlay badges show as soon as a card does | A card shows its badges once its image is drawn: at once for cards its row or grid asked for ahead, and after focus rests 1.5 s for a row loaded as focus reaches it | The images are drawn off the render thread, and encoding one stalls the frames drawn meanwhile (above) |
| Apple TV uses condensed font widths and tabular digits for card badges | Roku scales the text bitmap horizontally when space is tight and measures the actual Bold digits of the count | `roFont` exposes no width axis. Inter's packaged tabular variant is SemiBold and is reserved for timecodes |
| The request-status badge and its download bar mark watchlist titles outside the library | Not drawn | Roku lists no watchlist titles outside the library, so no card has the badge's data |
| Card overlay settings (badges on or off, presets, positions, colours, images) | Not offered; Roku draws what the web client saved | The web client is the only editor the contract names; tvOS reads the setting only too |
| A row whose items are all episodes, seasons, or series shows landscape stills (`SectionRow.isEpisodeRow`) | Only Continue Watching, in-progress, and "next" sections show landscape cards; a row of episodes, such as Recently Added TV, shows posters | Maintainer's choice (PR #38): landscape cards mark the rows that resume or continue watching, and the rest of Home stays posters |
| Continue Watching's header has an icon | Text only | No icon art ships, and `RowList` row labels are text |
| A card without artwork shows its ThumbHash, or brand glows with a film or TV icon | The brand glows without an icon | Decoding a ThumbHash image costs CPU per card on low-cost hardware, and an icon would add a node to every card |
| The hero backdrop decodes at the size it is shown | On the low tier it decodes at 819×504 and is stretched to 1229×756, on Home and detail pages alike. A poster that stands in for a missing backdrop decodes at 300×185 on every tier | Plan section 4.6: texture memory on low-memory devices. A poster decoded at the hero's width takes 1229×1843, though the server sends most at 300×450; one it passes on from elsewhere at a larger size looks softer |
| Home and a library's Recommended show every nonempty section the server returns, each with at most 20 cards and an Explore all card | At most 20 rows with cards; later sections do not show. Rows hold 20 cards and the Explore all card, as on tvOS; For You and Calendar rows hold 40 cards | Implementation plan section 4.8 bounds the metadata the rows keep, as well as their textures, on 512 MB devices |
| Apple and Android main Home load aggregate `GET /api/v2/home/sections` with cross-row diversity filtering | Home uses `GET /api/v2/home/layout` and `GET /api/v2/home/sections/{id}/items` (like Web). Included and separate rows skip aggregate diversity filtering, so titles can repeat across rows | Aggregate Home can exceed Roku's 2 MiB decoded budget. An included layout may still exceed it and retries once bare (section 5.5) |
| The row page reads 60 cards a page | 40, as Browse | Implementation plan section 4.8, as Browse (AG-631) |
| The Explore all card has a 0.5 px white 8% outline | No outline | Half a pixel does not draw at 1080p, and the card's frame already rounds its corners (AG-632) |
| A server's `section_item_limit_max` is remembered across launches, so the first Home read asks for short rows | Home capabilities (`include_items_max`, `row_item_limit_max`, and `section_item_limit_max`) are read once per server each session before the first Home or library rows, as Android TV does for `section_item_limit_max` | No registry write is needed for a value one request finds. The first rows wait at most 3 seconds for it, and a failed or timed-out read requests the Home layout without included cards and omits `item_limit` (AG-633) |
| The row page's empty and unavailable states have no button; Menu goes back | They have Back | A Roku state view needs a focus target, as the collection page's empty state has (AG-634) |
| A mixed library's Movies or Series view keeps its type on the row page, reading on until six new cards match | Both types show, as on the rows | The rows do not narrow a mixed library's sections yet (AG-280), and the page shows what the row shows (AG-635) |
| The row page keeps the pages it read when it shows again | It reads the row again after playback or a personal change | Continue Watching and Next Up move with playback, and Home and the list pages read again then too (AG-637) |
| Search reads 60 results a page and Browse 100 | 40 each | Implementation plan section 4.8 bounds the metadata kept on 512 MB devices |
| Home re-reads its sections when it returns and when watch state changes | Visible Home re-reads quietly on return, on wake, and after a profile event from the server. It checks every two minutes while the socket is unavailable | The events socket requires Roku OS 16. Roku OS 15 uses the same Home reads on a timer. Watch-state refreshes stop when another screen covers Home |
| Live TV and On Now come and go within seconds of a change to the profile's channels | The same on Roku OS 16 or later, and within two minutes on Roku OS 15 | The events socket requires Roku OS 16 |
| A failed Home shows the server's message, or "Failed to load home sections" | The message every browse page uses for a failed load, with Retry | Section 5.8; the client's copy lives in `locale/` |
| Library pages draw skeletons while they load | A centred 128 px spinner | One `Poster` instead of a placeholder per card on 512 MB devices |
| On a mixed library, each Recommended section shows only the tab's type | Both tabs show every item of a mixed library's sections | Not built (AG-280): the server's section reads refuse a type, so the client would filter each section and refill it page by page, as tvOS does, which `BrowseRows`' loading and dropping of rows around focus does not yet support |
| Collection groups appear as vertically stacked grids with uppercase headers | One grid of every group's collections in order, without headers | The owner's choice (2026-10-28): no toggle between groups; Roku's bounded grid has no section headers |
| A row of collections (web's `CollectionsRow`, silo-server #4410; tvOS and Android TV have none yet): the count is a badge on the poster, and another profile's shared collection says "by {name}" under its title | The Collections grid's card: the count under the title, and no owner line | The row reuses the grid's card, so both read alike; tvOS's and Android TV's collection cards name no owner either, and a name needs the login's profile list on Home and a new string (issue #92) |
| A server collection opened from a Home row of collections (web) lists only its titles in the card's `library_id`, so the page can hold fewer titles than the card counts (silo-server #4410's risks) | Its page lists every member the viewer sees, the titles `item_count` counts | Roku's collection pages narrow only a mixed library's Movies or Series view (above), as tvOS's do; from Home there is no tab to narrow by |
| The Sort, Filter, and Shuffle pills, each with its icon, are the first item of the Browse grid and scroll away with it | The pills stay above the grid, without icons, and the grid keeps its focused row at the top (fixed focus) instead of scrolling the page | `MarkupGrid` has no full-width header item, and no icon art ships |
| A collection's Shuffle button, with its shuffle icon, stands beside the item count above the grid | The Shuffle pill, without an icon, has the place Browse's Sort pill has, and the count stays on its own line under the title | Section 5.5; the collection page's title and count already sit where tvOS's large title does, and no icon art ships (AG-550) |
| The filter panel's rows carry SF Symbols: chevrons, a cross on Clear, an arrow on Reset filters, and a check on Done | Its radio, box, and check marks are drawn art; the chevrons and Clear's cross are Inter's ‹, ›, and ×; Reset filters has no mark | No icon art ships for the rest, and the packaged Inter subset has those three glyphs (assumption AG-380) |
| A filter set whose `groups` pass 32,768 characters goes to `POST /api/v2/catalog/query` | Every Browse read is a `GET` | A remote picks a value at a time; it takes hundreds of values to pass the limit (assumption AG-380) |
| A shuffle that cannot start shows the alert "Couldn't Shuffle" with why | "Couldn't Shuffle." and why show top centre for four seconds | Roku's passive notice line needs no focus, as for a refused personal change (assumption AG-381) |
| The Shuffle pill, Up Next's "Shuffling" badge, and Pick Another carry a shuffle symbol | Text only | No icon art ships for it |
| The focused alphabet rail is a 96 px column the grid makes room for, its chips centred in it | The grid stays where it is under the rail, and the 38 px chips keep to the column's right edge (x 1850–1888), clear of the grid's last column | Reflowing the grid as focus enters the rail would lay out every card again |
| Focus enters the rail at the letter nearest to where it was (the focus engine) | At the chosen letter, else All | Roku has no geometric focus engine; the chosen letter is where a viewer filtering by letter goes next |
| A library tab opens the library chosen last across launches (tvOS and Android TV) | The library chosen last is remembered until the app closes; Browse's sort and filters are remembered across launches, as on tvOS, and its letter only while its page stays on the stack | The session's registry section holds only the session and profiles (plan section 4.3); Browse's choices have a bounded section of their own (assumption AG-382) |
| The Search keyboard is full screen, with a single row of results under it | A `DynamicMiniKeyboard` (a–z, 0–9, clear, space, delete, and voice) in a column on the left has focus when Search opens and stays on screen; the filter, count, and a grid of four 240×360 posters across fill a column to its right. Both columns start at y 232 | While a keyboard has focus, Roku OS draws a "Skip the remote. Use your phone." banner with a QR code over x 720–1920, y 0–203, and apps cannot turn it off; it covered the old top keyboard's text field (Ultra, OS 16.0.4). Roku draws `DynamicKeyboard` at its own size, which left room for most of one row of posters beneath it (AG-319) |
| The keyboard's Search key runs the query and moves focus to the results (Android TV) | Play on the keyboard runs the query and moves focus to the results, or to the filter when there are none; from results still loading, focus goes to Retry if the search fails and back to the keyboard if nothing matches | Roku keyboards have no Search key |
| While results load, Search shows only a spinner | The count line reads "Searching…" above the spinner | The audio guide reads it after the keyboard's own speech (plan section 4.9) |
| The result count reads "About N results" or "N+ results" when the server's total is estimated or missing (Android TV) | "N results" from the server's total, and no count without one | The grid drops pages it no longer shows (plan section 4.8), so it cannot count what it has loaded |
| Leaving Movies or Series for Home returns to Home as it was (Android TV) | Home and each library page are separate stack roots: Home loads again, with focus on its Home tab, as tvOS rebuilds it | One root screen alive keeps the 512 MB player within its memory budget (plan sections 4.5 and 4.7) |
| The detail metadata line leads with the content rating in an outlined 18 px Bold chip, and its 45% dots are 22 px SemiBold | The rating sits in Home's hero chip (15 px SemiBold on a white 7% fill, 5.5), and the dots are in the line's 24 px Medium | One chip for both heroes (AG-292), and the type scale has no 22 px SemiBold dot style |
| TMDB's score in the metadata line carries TMDB's logo | "TMDB 7.8" in text, as IMDb and RT are | No logo art ships |
| The detail title's subtitle is letter-spaced 1.5 pt | It is not letter-spaced | Roku `Label` has no tracking, and hair spaces (`theme.tracked`) would space 40 px capitals about twice as wide |
| A focused round button (Start Over, Version, Audio, Subtitles) widens with an animation | Native 280 ms width and position animation with delayed label reveal on the normal tier; immediate layout on the low tier | Native interpolators keep motion off script-driven per-frame layout; low-memory devices avoid the extra animation work |
| The Version, Audio, and Subtitles menu is Liquid Glass tinted black 45%, with a 14 px monospaced header, and opens and closes over 0.18 s | The menu panel's gradient art (`theme.art.PANEL`), the header in Inter Medium spaced with hair spaces, shown and hidden at once | Roku has no blur and ships no monospaced face; animations cost frames on 512 MB devices |
| The readout's items sit in slots 313, 364, and 338 px wide (`TVPlaybackSelectionSummaryView`), a value too long for its slot shrinks to 75%, and its labels are letter-spaced | The items flow inline, 20 px apart, as tvOS's `movie-detail.jpg` shows them; a line that would pass 1031 px cuts its longest values with an ellipsis; the labels are not letter-spaced | Decision AG-292 (3) from the reference screenshots; Roku `Label` has neither a minimum scale nor tracking |
| A menu that fits neither below its button nor above it is pinned 48 px from the screen's foot | It opens below the button or above the readout, on the side with room for more rows, and shows as many rows as fit there, scrolling the rest | Pinned, a long Subtitles menu covered its own button and the readout (hardware run 26, AG-292) |
| After Auto clears a title's subtitle choice, the readout resolves Auto with the profile's subtitle language from the app's preference store, without a mode or the item's remembered track | At once it resolves Auto without the remembered track, with the language and mode the page read; once an Auto pick's write lands (audio or subtitles), the page reads the item's tracks again and names what the server's preferences now play | The watch projection carries the series' own language and mode without the profile's, and the client keeps no preference store; until the read answers, a series' language or mode can still show (AG-292) |
| Version opens whenever the item has a version, and Auto picks across every file (tvOS `b90a86ea`) | Version opens only when the current edition has two files or more, and Auto stays in that edition | The owner's rule for every client (silo-roku#62; silo-apple#1140 brings tvOS to it) |
| The Edition and Version buttons' glyphs are SF Symbols' `rectangle.stack` and `play.rectangle.on.rectangle` | Drawings of the same shapes in the row's 3.4 px stroke (`images/detail/edition.png` and `versions.png`, from `scripts/detail-art.py`) | Roku has no SF Symbols. The owner made the Apple TV pair the glyphs for every client (assumption AG-225), replacing Roku's earlier film frame for Edition |
| A disabled setting takes focus where the platform lets it, and is read out as disabled | Up and Down pass over the disabled subtitle Language and Fallback subtitle language rows, so the audio guide never reads them | Roku draws its own focus (section 5.1) and has no disabled state; the detail page's disabled buttons behave the same |
| A selector that cannot open yet is disabled | It is dimmed to 40%, and Left and Right pass over it | Roku draws its own focus (section 5.1) and has no disabled state |
| A remembered audio track applies through the server whenever a start names none | The page reads the remembered track (`GET /api/v2/audio-prefs/{key}`) and starts on it as the viewer's choice | Built when Roku's start named the profile's language's track under Auto (assumption AG-227); Auto now names the server's effective track (section 9.7), which follows the remembered one, so the read only changes how the page marks it (assumption AG-284) |
| OK on the value a Subtitles or Audio menu already shows saves it again, so a seeded Off becomes the title's own preference (`TVActionPopoverMenu`, `persistSubtitleSelection`) | A pick that changes nothing saves nothing | The page seeds Off from the profile's settings; saving it again would keep the title Off after the profile's subtitle setting changes (assumption AG-288) |
| The episode rail keeps the five seasons nearest the one shown, and reads the seasons either side in the background | It keeps three, and reads the next (or previous) season once focus is two cards from the rail's end | Implementation plan section 4.8 bounds the metadata and cards kept on 512 MB devices |
| Resting on a season pill switches season after 70 ms | After 300 ms | A season not yet read is read when the viewer stops on it, and its cards replace the rail's; switching only where the viewer stops keeps requests and texture churn down on 512 MB devices |
| While a series' episodes load, Play reads "Loading episodes…" and is disabled | Play plays the server's play target at once and names its episode when the episodes arrive | The server names the play target (section 8.3), so nothing has to wait |
| A hidden episode still is blurred at radius 24 (Android TV: a blur over a 256 px decode, or the ThumbHash alone before Android 12) | The still decodes at most 16 px wide (catalog.spoilers.blurSize) and is stretched to the card, which Roku's renderer smooths into a blur of about the same strength | SceneGraph has no blur, the server's image API has no blurred variant, and a ThumbHash drawn as a picture would need a decoded file per card on a Task; the small decode also costs less texture memory than the sharp card (AG-462) |
| The spoiler settings the server last confirmed are cached per server and profile across launches, so a cold start hides at once | Kept only for the session: a cold start hides nothing until the shell's read answers (two small requests, usually before Home's rows); returning to a profile read earlier in the session applies its answer at once | Roku's 32 KB registry is already split between the session, saved servers, and Browse's preferences (AG-465) |
| The spoiler settings refresh on return to the foreground | They refresh when a page with the top bar starts, and when Settings reads or saves them | A Roku channel is not resumed from the background (AG-466) |
| The series hero hides an episode's description only when both its rail row and its playback detail say it is unwatched | The rail card's watch state decides | The page reads an episode's watch detail only once focus rests on it (section 5.6); the rail card is the state on screen |
| A multi-episode video's hero reads "S1·E4–E5 · 2 episodes" on its metadata line (`detail.episodeRangeCode`) | "Season 1 · 2 episodes" | Roku's hero names the season in words, and the catalog ships no "Episodes 4–5" wording for Roku; Play names the range |
| A multi-episode video's episode tabs are 38 px pills (`TVHeroEpisodePartTabs`) | 36 px | Roku's nearest capsule 9-patch is 36 px (`images/firstrun/capsule_36_fill`) |
| An episode folded into another's video, opened directly, opens that video's card (tvOS's `selectFoldedEpisodeAnchor`) | It stays itself, with a "Part of …" link above the action row (Android TV) | The approved design for the TV apps keeps the episode the viewer asked for |
| The player's episode tag, Up Next card, and Watch Party's episode lines name a multi-episode video by its range (`EpisodeLabel` with `end`) | They name one episode, as "S1 · E4" | Those lines' strings have no range form for Roku yet, and the card and Play already name the range; adding them is follow-up work |
| The Details table has no Genres row | Genres is a row (Android TV) | The metadata line shows only the first two genres |
| A detail page visited lately paints at once from a cache of 20 pages and refreshes quietly | Every visit reads the page again, painting the card's seed meanwhile | Implementation plan section 4.8 bounds the metadata kept on 512 MB devices |
| Rewind and fast-forward skip (Android TV) | Rewind and fast-forward drive the rate ladder | Roku remote convention |
| While a spot is picked, a line under the timeline says what Select and Back do | No line: the timeline stands alone | The text is not among Roku's translations yet |
| An episode of a series named by date shows its date in the player's rows | Its number, as everywhere in this app | Roku has no names by date yet |
| Subtitles move up to stay above the player's controls | Silo's own (Chinese, Japanese, and Korean text) move up; the ones Roku draws hide while the controls or the timeline show, and return after | An app cannot move the captions Roku draws (the owner's choice, 2026-12-30) |
| Info's row names the button that opens full details ("Select") | No hint; OK on the row opens them | The button is called OK on a Roku remote, and the row's highlight already shows it can be opened |
| New chapter pictures arrive over the playback control socket (`chapter_thumbnail_ready`) | The player reads the title's details again (section 5.7) | Roku has no such socket before OS 16, and opening it would make the app answer remote commands |
| The chapter pictures near the current one load a few seconds into every title | Only on the standard memory tier; elsewhere they load when the controls open | Memory on 512 MB devices |
| A film's controls and a TV channel's are the same | A channel keeps its own overlay for now | To build: the channels and the channel list follow in their own changes |
| The player has a bottom-240 px gradient ending at black 55%, with a shadow behind the title footer | A bottom-600 px gradient ending at black 94%, reaching 72–76% behind the series, title, and episode tag | Covers Roku's fixed title block and preserves muted-text contrast over bright video without additional text nodes |
| A start or a stall shows only the centred spinner | Roku's own states also show by name in a capsule at the top right: "Stopping…", "Playback progress is pending…", and "Loading subtitles…" (until the content's first frame, section 9.7); a notice waits while the spinner or the capsule shows | The player's durable stop and sidecar downloads have no tvOS counterpart, and a notice that came during a stall expired unseen behind it (hardware run 23; assumption AG-262) |
| The hold indicator's thumbnail has radius 20 corners and a 1 px white 18% outline; its hint names Siri Remote gestures | Square corners without the outline; the hint names Roku keys ("← → Speed, OK Play, Back Cancel") | Over video Roku can round an image only with a `MaskGroup`, which does not clip on devices without OpenGL (plan section 4.6); a square outline would cross rounded art |
| The segment pill (Skip Recap, Skip Credits) sits 96 px up, or 156 px over the controls | It sits where Skip Intro does (156 px up, 460 px over the controls, on the safe area); the two never show together (assumption AG-661) | At tvOS's raised place it would cover the scrubber's right end and the time left; Skip Intro's place clears the controls (assumption AG-260) |
| Skip Credits on credits that run to the end, with nothing for Next Up to show, ends the item there | It seeks to the end, and the end follows when the Video node reaches it, a moment later (a `seek_reanchor` on a remux), then opens Up Next as Finished | The player has no end of its own: Roku's `finished` drives the session's stop and Up Next's end (section 9.5), so the skip reaches it as Skip Forward to the end does (assumption AG-321) |
| A SiloControl seek moves the playhead under Next Up and leaves it open: over skipped credits its 10 s countdown runs on and starts the next item, and after the end the seek is refused | A phone's seek while Up Next shows is Keep Watching, then the seek; after the end it plays the title again from there, as a new session, as a spoken seek does | The viewer chose to stay with this title, and over skipped credits the countdown counts the clock, not the playhead; every viewer seek takes one path (`viewerSeek`, assumption AG-321) |
| An item that Skip Credits finished, or that closes with Next Up open in its window, reports its runtime as the final position | The stop's final sample is the position playing (section 9.5) | The session reducer reports only the Video node's position; whether the server then counts the item watched follows its own rule, not checked here (assumption AG-321) |
| Focused pills grow (Play Next Up 1.085×, Keep Watching and Back 1.06×, Skip Recap and Skip Credits 1.025×, the failure screen's buttons 1.055×) | They change fill and width only | Section 5.2's pill rule: only the Sort pill, first-run buttons, fields, and Skip Intro scale; the owner's call is open (audit U3, assumption AG-265) |
| The failure screen shows one message at the top of the safe area, as coded | A 30 px title over the message, the stack centred on the screen | Roku's failure copy is a title and a message (`playback.player.errorCopy`), as its other errors are; centred, the stack stays clear of overscan (assumption AG-266) |
| Info's NOW PLAYING column ends with the chapter; Stats shows buffer, network, and engine figures; Info and Stats page with Down and Up | NOW PLAYING adds a File row (container, the plan's bitrate, size) after the chapter; Stats shows the plan's source and the `Video` node's state; the pages do not take focus, and the overview takes the whole lines left, the last ending in an ellipsis | Roku's player reports neither tvOS's buffer and network figures nor an engine name; the device runs read the file facts; with the overview clamped Info fits its 380 px panel. Regrouping the stats (silo-roku#82) is separate work |
| Down from the transport row opens Info (`TVPlayerTransportCluster.onMoveCommand`) | On a TV channel, Down opens Info only while the controls are hidden; on the buttons it does nothing | Silo's choice for both TV apps (the Android TV port of silo-apple#1449 does the same): Info stays one key away from playback, and a stray Down on the buttons does not cover the controls |
| Every chapter card in view shows its preview | The cards in view load at most three preview sheets at once on the standard memory tier and one elsewhere, nearest the focused card first (`playback.trickplay.chapterSheets`); a card whose sheet is left out, fails, or has expired URLs shows its number | Roku's `Poster` decodes a whole sprite sheet (up to 1600 px) for each tile it shows; the budget keeps the strip within a low-memory Roku's texture memory |
| The HUD's lists scroll natively and end on part of a row at the menu's edge; a picker centres the checked row | Menus and pickers show whole rows only, a menu scrolling a row's top to its own (its section's header with its first row) and a picker a row at a time, opening with the checked row near its middle | Hardware run 26: a row or line cut at the panel's edge read as a fault (decision AG-292 (1); assumptions AG-294, AG-295) |
| Subtitles draw under the controls: the controls and their gradient cover a cue while they show | Roku's captions are hidden while the controls show (under a menu too, but not under Info or Up Next), and return as they hide; content within 3 s of its first frame is left as it is | Roku draws captions above the UI at a place of its own, so a cue crossed the scrubber and the time row (hardware run 26). The node's own `suppressCaptions`, which Roku documents for UI drawn where captions are, hides them without touching the caption mode or the subtitle selected (assumption AG-293) |
| The Playback menu has Speed (0.75× to 2×) and Aspect (Fit, Fill, Stretch), kept in `player.playback_speed` and `player.video_gravity` | No Speed or Aspect rows: video plays at 1× and fits the screen, as Roku draws it. Without a choice of quality PICTURE shows the quality as a line. A phone's `set_playback_speed` and `set_video_gravity` are refused ([`silocontrol.md`](silocontrol.md) section 6.5) | Roku documents no playback-rate control and no scaling or cropping for the `Video` node (developer documentation and Roku OS 12.0–15.3 release notes, read 2026-10-28). Its one rate field, `playbackSpeed`, is undocumented: Roku switched it off for every app in 2024 and says not every device can play at other speeds, and other channels report models that stop at 2× (assumption AG-433). The node keeps the picture's shape inside its rectangle, so Stretch cannot be drawn; Fill would rest on a node larger than the screen, which nobody has shown to crop on hardware and which screenshots cannot show, since they never capture the video plane (assumption AG-434) |
| The Subtitles button shows only with tracks or a way to search for or make subtitles | It always shows | The Subtitles menu holds Roku's caption mode, the only switch for captions carried in the video stream (CEA-608/708), which no subtitle inventory lists (criterion 4.8) |
| A downloaded subtitle is registered on the playing stream at once, at a stream URL the player builds, and selected without a reload | The player asks the server for a plan that lists it (a `track_change` keeping the selection), then chooses its row; the title reloads at the position to carry the new sidecar (section 9.7) | The client never builds a stream URL (AGENTS.md), and content on the `Video` node never takes another track (hardware run 19) |
| The Playback menu has a Sleep timer | No Sleep timer row | The sleep timer is planned but not built (section 3.3) |
| The Subtitles menu has OPTIONS (AI Subtitles…, Search Subtitles…), Timing (delay, sync to audio, reset), and Style (appearance, brightness) | OPTIONS holds Search Subtitles… alone, and there is no Timing or Style | Subtitle translation, sync, and delay wait on the owner (section 3.3); Roku draws captions in the viewer's system caption style |
| A search result's score is a badge coloured by tier (70 and up green, 40 amber, else red) over "Match" | "88% match" leads the result's second line | The panel reuses the menus' text rows; `playback.subtitleSearch.scoreTier` keeps tvOS's tiers for a badge later |
| The language list is the app's whole playback-language catalog | 43 languages, the ones the client's strings name | The client names no others (`language.*` in `locale/`); a search takes any language the server knows, so the list can grow with the strings |
| With no track in the subtitle language, forced subtitles fall back to a forced track in any language; Always on without a subtitle language plays the best track in any language | The fallback is a forced track in the audio's language, or none; Always on without a subtitle language does the same (`playback.options.autoSubtitle`) | Neither starts subtitles in a language that is neither the viewer's choice nor the audio's, and Show Forced Subtitles alone decides about that fallback in every mode |
| The Subtitles menu's TRACKS holds the subtitle rows | TRACKS adds a Captions row under Subtitles, naming Roku's global caption mode and opening its picker: Off, On, On replay, and On mute (Roku TVs only); while a subtitle is burned into the video, or captions Off set one aside, only Off and On, and Off asks the server for the stream without it. On mute is checked whether the picker or Roku's own menu set it, and stays checked as the TV is muted and unmuted | Criterion 4.8 (plan section 6.10); burned-in pixels cannot follow a caption mode |
| The remote's Menu or Settings key opens the player's options (Android TV) | The menus open from their buttons, and Info from Down with the controls hidden; `*` opens Playback on Roku players that pass it on, and on a Roku TV, `*` during playback opens Roku's own menu, whose Accessibility entry holds the caption setting | Roku TVs take `*` during full-screen playback whatever has focus (hardware run 6, assumption AG-117); Roku remotes have no Menu key |
| The detail readout names the track the server's preferences choose | Under Auto, the readout names the audio the start plays on this Roku (the server's unconverted same-language swap) and reads "Auto · None" for a subtitle the server refused for the file this session, or with a fallback subtitle language set, what plays instead | tvOS and Android TV play TrueHD and draw bitmap subtitles themselves, so the server's choice is what they play; on Roku it was not (hardware run on the TCL, 2026-11-24) |
| Tracks change only in the app's menus | Roku's own `*` overlay, reached with the controls hidden, can change audio and subtitles; a change that names one inventory track becomes a `track_change`, and any other is undone | Criterion 4.4 keeps the overlay; the plan owns track identity (section 9.7) |
| Turning captions on has no effect on the playing stream | With subtitles Off, turning Roku's captions on (in the Captions picker or Roku's own menus) reloads the title at its position, without the subtitle sidecars it carried | With captions on, Roku shows a carried track in the caption language whenever none is selected (`Video.currentSubtitleTrack`) |
| A subtitle the profile's preferences choose shows at once | It is selected, and shows while Roku's caption mode is on | Roku's caption mode governs captions (criterion 4.8), and the client does not turn it on at load |
| A sign that an SRT cue places at the top with an override tag (`{\an8}`) shows at the top (Android TV, whose Media3 SubRip decoder reads the tag) | It shows at the bottom, without the tag | Roku documents no placement for SRT cues and prints override tags as text (hardware run 16, Roku drawing an MKV's own track), with no documented way to hide them; the client removes the tags from SRT sidecars and never lets Roku draw a container's track itself (section 9.7) |
| One intro, credits, recap, and preview per file (Android TV) | Every `marker_segments` range, each skipped or drawn on its own | Section 9.8; the server's collection replaces the single markers |
| The scrubber has rounded ends and a buffered range | A square track with the played range | The ladder's 100 ms tick only moves `Rectangle`s |
| A chapter row's number is 20 pt rounded SemiBold and its time 20 pt; the playing chapter's glyph is SF Symbols' `play.fill` | Both 22 px SemiBold, the setting value's style; the player's own play glyph, 18 px | Roku ships no rounded face, and the panel's existing styles keep the font set small (assumption AG-432) |
| A seek session started with the controls hidden shows only the top-centre hold indicator | Only a held Left or Right does; Rewind and Fast-forward show the controls and scan on the scrubber, with the 340 px preview card over the scrub point | Testers read the indicator's 480 px thumbnail as small next to the scrubber that Left and Right bring up, and the transport keys are the Roku remote's usual way to scan |
| Holding Left or Right on the focused scrubber starts a fixed-rate auto-seek; OK there commits a scrub and then toggles play/pause | The same 300 ms hold and rate ladder as with the controls hidden; OK commits, or toggles when nothing is pending | Section 5.7's key table; Roku documents no key repeats for a held key |
| No Replay key | Replay skips back by the skip-back value clamped to 10–25 s, with "Instant replay" captions for the replayed span once its seek commits; a Replay that Back cancels, or whose merged seek lands past where it was pressed, shows none | Certification criteria 4.8 and 4.9 (implementation plan section 6.10) |
| Scrub previews come from the server's sprite sheets or, without them, from frames the player cuts from the stream | The server's sheets only; a title without them shows the time and "Previews aren't available for this title" | Roku apps cannot read frames from the `Video` node |
| A sheet decodes at full size, and only the latest one stays decoded | A sheet decodes within 1600 px on each side (a default 300 px thumbnail at 160 px, drawn 320 px wide on the card and 480 px held); the sheet in use and the next one in the direction of travel stay loaded, the sheet in use alone on the low tier | Texture memory on 512 MB devices and sheet changes at 32× (plan sections 4.8 and 6.9; hardware test H20); the drawn size costs no texture |
| On tvOS, Keep Watching and Exit Playback stack when their labels need more than one row | Roku uses Keep Watching and Back on one row, as on Android TV. Keep Watching grows to fit its label and Back follows it by 20 px. | The shorter Back label lets the pair fit in every shipped language (AG-665). |
| The next episode's still fills the screen behind Up Next, dimmed, around the video | No still: the rest of the screen is black | Roku draws video beneath the UI, so a full-screen image would cover the shrunken video |
| A shuffle's next pick that fails to start returns to Up Next with "Couldn't start the next pick. Try again or go back." | The player's failure screen shows, with Retry and Go Back, as for any next item | Roku starts the next item as a new session of the same player (assumption AG-100), whose failure screen serves every start (assumption AG-381) |
| A shuffle plays every part of a multi-part item before moving on | A multi-part pick plays as its start plans it, from its beginning | The Roku player chains no parts on any start (assumption AG-381) |
| The auto-play toggle shows with any pick | It is hidden, and nothing counts down, while Roku's autoplay setting is off | Plan section 6.10 (certification) |
| The Menu button on Finished (nothing to play) replays the end, as Keep Watching does | The remote's Back key leaves the player, except after an early end (section 5.7), when it resumes where the video stopped | Roku's Back leaves playback; replaying would keep the viewer on a screen whose only button replays |
| Keep Watching after the end replays the last 10 s in the same session | It starts the item again 10 s before its end, as a new session | Roku's session has stopped by the time its video ends |
| Siri (tvOS) and the Google Assistant (Android TV) drive the system player's transport | Roku voice transport commands (`roInput.EnableTransportEvents`) take the remote's paths: "play" and "pause", "fast forward" and "rewind" start the speed ladder, "replay" is Replay, "rewind 30 seconds" or "forward 10 minutes" seeks, "start over" seeks to the start, "skip intro" presses Skip Intro, or else the Skip Recap or Skip Credits pill, while one shows (timed, or returned with the controls up), and with none is "next", which is Up Next's Play Next Up, and "stop" leaves the player. A seek or scan while Up Next shows closes it as Keep Watching does; after the end, "start over" and a seek replay the title as a new session. "Turn on captions" changes Roku's global caption mode, which the player already follows (spec 9.7) | Roku delivers voice commands to the app as transport events and expects an answer for each within 5 s (`source/playback/voice.bs`); criterion 4.11 does not require them below its threshold |
| An On Deck item without a backdrop or still reads its detail for one, and is left out without | It shows as Home's Continue Watching card does, its poster standing in | A detail read per card is avoided; Home's cards make the same choice |
| A screen-level error puts a headline for its cause ("Something went wrong", "Not found") over its message, with Try Again | Home, the libraries, detail, and the profile picker show their one-sentence message as the error's title, without a second line, and Search its own title over a line; the button reads Retry (Try again on the picker) | The client's error copy is one sentence per screen (`locale/`); a copy change of its own adds headlines by cause (assumption AG-285) |
| The person page scrolls as one view: the header scrolls away as focus moves down the filmography grid | The page moves up once as focus enters the grid, so the grid sits at Browse's place (y 332) with the pills above it; the grid then keeps its focused row at the top (fixed focus), as Browse does | `MarkupGrid` has no header item; one move keeps the pills and the grid's two rows on screen (assumption AG-340) |
| A person page reads 60 credits a page into a lazy grid, and All sends no media type, so a person's audiobooks and books list too | 40 a page into Browse's bounded grid (`catalog.grid`), holding at most the memory policy's pages; All sends `type=video` (movies and series) | One memory budget for every paged grid (plan section 4.8); this client has no audiobook or book pages to open |
| A person whose biography, photo, or birth date is missing gets a provider refresh (`POST /api/v2/catalog/people/{id}/refresh`) and a "Loading metadata" capsule while the page polls the person every 3 s for up to two minutes | The person is read once; what the refresh finds shows the next time the page opens | The phase keeps server writes out of person pages; a plain person read already queues a refresh when one is due (`prefetch` in the contract) (assumption AG-341) |
| The filter pills grow 1.06× with a 2 px outline when focused, rest at `#15171C` 55%, and are `#0E0F12` when selected | They are the season pills: white 5% at rest, white 20% selected, white with black text when focused, without an outline or a scale | Section 5.2's pill rule; one pill row component on detail and person pages |
| A portrait photo that fails to load shows the image view's missing-art placeholder: the person's ThumbHash, or a symbol | The name's initials show, as they do without a photo | One fallback for both cases, as the profile avatars do; the page does not decode the person's photo ThumbHash (assumption AG-340) |
| The person page is blank until the person is read; a failure shows the error's headline for its cause | A spinner shows until then; "Person not found" with Back, or "Can't load this person." with Retry | Section 5.8's loading state; the client's one-sentence error copy (assumption AG-285) |
| Watchlist and Favorites are root pages under the top bar, which stays with the avatar; History is a pushed page | All three are pushed pages without the bar; Back returns to the page below with focus on the avatar | One page type for the three lists; the bar's selected tab has no state for a page that belongs to no tab |
| Watchlist and Favorites read the whole list (up to 100 pages of 200) into an 8-column grid of 176 px posters; History reads `GET /api/v2/catalog?source=history` 60 at a time | Each list reads its own endpoint (`/api/v2/watchlist`, `/api/v2/favorites`, `/api/v2/history`) 40 at a time into Browse's six-column grid of 260×390 posters, holding at most the memory policy's pages | One bounded grid (`catalog.grid`) and its memory budget for every paged list (plan section 4.8); the contract's own list endpoints |
| Watchlist's empty state says "Tap the bookmark icon on any item to add it here", Favorites' "Tap the heart icon on any item to add it here" | "Add titles from a detail page and they will appear here." and "Add favorites from a detail page and they will appear here." (the iOS words), with a Back button | A remote has no tap, and a page without the bar needs a way out from its empty state |
| A card's context menu (press and hold) offers Play or Resume on Continue Watching, Mark as Watched, Favorites, and Watchlist, and on Home Remove from Continue Watching or Next Up; a Watchlist or Favorites page drops a card whose flag turns off. History offers no removal | Options (*) on a focused card opens the same menu, in the same order, on Home, the library tabs, Browse, collections, Search, person pages, More Like This, box set pages and rows, and the Watchlist, Favorites, and History pages (`source/catalog/cardMenu.bs`); Favorites and Watchlist show only when the server offers the lists. History adds Remove from History (`POST /api/v2/history/remove`, the card's item, which for a series covers its episodes). A change shows on the card at once and goes back with the notice if refused; Home and Recommended read their rows again after one. A card read before another page's change takes the change when its menu opens | Roku has no press and hold: a list consumes OK on press. `*` is Roku's options key. Development builds keep `*` on Home's bar for the diagnostic screen |
| An episode card's context menu marks that episode watched or unwatched | More on a series page has Mark Episode Watched or Unwatched for the episode Play plays (the active one) | Roku's episode rail has no context menu; the action row already names that episode |
| More also offers Find Trailers and Watch Party where they apply | Shuffle, Show Series Info while the hero describes an episode, Favorites, the watched rows, Translate Description while the page offers it (section 5.6), and Watch Party where it applies ([`watch-party.md`](watch-party.md) section 4.1) | Scope (sections 3.3 and 3.4); Find Trailers (`POST /api/v2/catalog/items/{id}/trailers/refresh`, offered by `GET /api/v2/capabilities/trailers`) fetches remote videos, which Roku leaves out (next row) |
| A box set card draws two sleeves peeking above its poster and a watched-progress bar along its foot | The poster with the BOX SET and film count pills, and "5 / 8 watched" in its caption | Roku cards draw no art outside their frame, and poster cards have no progress bar (5.5); the caption carries the count |
| Search asks for five box sets and lays them out in the six-column grid above the titles, which scroll with them | Four, one row of the search grid's four columns; the row makes way while focus is in the titles | Search's results column holds two poster rows (section 5.6); scrolling the column would put a partial row under the filter |
| The box set page's Play shows the verb with the film's title beneath it | "Play <film>" or "Continue · <film>" on one line, as the phone and web apps word it | The action row's pill holds one label (section 5.6) |
| The movie on screen in a box set row is outlined and labelled THIS FILM | A THIS FILM pill at the poster's top left, the calendar card's pill | Roku cards draw only the focus outline; the pill reuses the card's badge |
| Trailers & More also lists the item's remote trailers and clips (`videos`, YouTube only), captioned "YouTube" with YouTube's still, which open in the YouTube app; tvOS drops them when the app is not installed | Only the local extras, which play in Silo's player | Certification criterion 5.3 forbids opening another app, and the server gives a remote video only as its site and key (`ItemVideoInfo`), with no stream it hosts or relays (silo-server `3e2d306b2`; assumption AG-361) |
| A theme fades in to 35% of the volume over 300 ms and fades out as it stops | It plays at the TV's volume and starts and stops at once | Roku's `Audio` node has no volume or gain field, only `mute` (AG-363) |
| A theme pauses while the app is in the background and resumes on return | Pressing Home closes the app, and the theme with it | Roku keeps no app running in the background without Instant Resume, which this client does not use |
| Themes in MP3, AAC or ALAC in MP4, FLAC, and WAV play as they are | MP3, AAC in MP4, M4A, or ADTS, and FLAC play as they are; the server converts the rest to AAC in MP4 | The `Audio` node's stream formats are mp3, mp4, es.aac-adts, flac, and hls (assumption AG-362) |
| Theme music shows whenever the server knows the settings | Shown under Appearance as a single Theme music control (`Off \| Once \| Loop`) only when `GET /api/v2/catalog/themes/capabilities` answers available | Section 3.3: Settings shows only what the client can use here (assumption AG-364) |
| Watchlist and Favorites always show (neither tvOS nor Android TV reads a capability) | They show only when `GET /api/v2/capabilities/personal-lists` answers `available` and `allowed`: the avatar rows, the Watchlist button, and More's Favorites row | The phase gates them on the server's capability (assumption AG-323); an older server without the document hides them |
| A refused change shows the alert "Couldn't Update Item" / "Your change wasn't saved. Please try again."; an unanswered one is held until the viewer discards it | The change goes back and "Couldn't update item. Your change wasn't saved." shows top centre for four seconds; an unanswered write counts as refused and nothing is held | Roku's passive notice line needs no focus; no held-change list is kept (assumption AG-326) |
| The connection speed test times one streamed download in 500 ms windows, following the probe's redirect without credentials | Back-to-back chunks, each timed whole and spread over the windows, which reads low by the gaps; only against a server with `bandwidth_probe_location_v1`, whose credential-free URL is fetched without the redirect | Roku shows no bytes inside a transfer, and forwards profile headers across a redirect (assumptions AG-391 and A-14) |
| Buffering is told from a slow device by the buffered duration, and plan summaries survive the app's exit | No renderer waits; a progressive plan measures no throughput, so it lowers before its first frame only on its 20 s deadline's failure path and omits `headroom_kbps` in `plan_summary` (while still reporting `clean_played_ms`); an HLS plan's `headroom_kbps` sums segment download durations where the others take the union of receiving spans; a plan the Home button ends sends no summary; no foreground check | Roku reports only a fill percentage and segment downloads, and gives a channel no exit callback or background state (AG-390, AG-391; Android TV keeps no exit journal either) |
| Search lists "Available to request" under the library's results: the first 12 titles of the first page, while the query is longer than one character | A fourth segment, Request, searches titles to request page by page into the same grid | Search's results are an endless grid, so nothing below them would ever show; a segment is one press from the query (assumption AG-406) |
| The Requests hub has no See all for Discover rows (`.requestDiscoverRow` draws nothing on tvOS; Android TV has it on phones only) | A trimmed Discover row ends in See all, which opens the whole row page by page | The server pages any row since #3193, and a trimmed row otherwise hides titles the admin chose (assumption AG-402) |
| tvOS and Android TV skip the studio, network, and genre rows | They show as rows of brand cards, and a brand opens its titles (a genre's movies) | The contract has a client draw a brand row from its brand list; the web does (assumption AG-403) |
| The hub reads every page of the account's requests, and fails whole if either read fails | "Your requests" reads the 50 newest, loads as its own row, and is left out when its read fails; See all opens the rest in My Requests | One page of 50 bounds the row's memory (plan section 4.8); one row's failure does not hide Discover (assumption AG-404) |
| My Requests (`.mine`) groups the requests in rows by In progress, Needs you, and Available; tvOS reaches it only from iOS | A grid of every request, newest first, opened from See all on "Your requests" | A cursor-paged list cannot be grouped without reading it all; the row on the hub already groups the newest (assumption AG-405) |
| A long press on one of the viewer's pending requests offers Cancel Request | Options (*) does | Roku has no press and hold (as the card menu, section 5.3) |
| The first Discover row carries the eyebrow "DISCOVER" over its title | Each row shows its title alone | A `RowList` row has one label (assumption AG-409) |
| The hero shows a request's stage on the four-step track, and the request page an eyebrow ("Not in your library", "Requested") | The hero shows the stage as its badge; the request page's status strip has the track; no eyebrow | The hero's badge line is the place for a short status; the library hero has no eyebrow (assumption AG-409) |
| The request page finds the viewer's request among every page of `GET /api/v2/requests/mine` | It reads `GET /api/v2/requests/{id}`: the request the title names, or the one the opened card was | One small read in place of up to 100 pages; Request Again needs the ended request, which only a card of it names (assumption AG-407) |
| Notify Me's notices end with a period (tvOS); Android TV says "Notify me when available" | tvOS's words | tvOS is the reference (section 5.1) |
| People and the Audiobooks chip in search; Home row reordering; Manage on the profile picker; Create Account on sign-in; the Home hero's air date and cast line; the marker on AI-translated subtitle tracks | Not in the first release | Scope (sections 3.3 and 3.4); deferred controls keep their positions when added |
| The description translation's status ("Translating…", "Translated by AI") follows the translate symbol | The words alone, under the detail synopsis and leading Home's meta line | No symbol art ships for it; the words carry the meaning |
| Each Featured card on the marquee runs its own translation, so several can run while focus moves along the row | One at a time: resting on another Featured card stops the run before it starts the next, which may start again when its card shows again | Keeps the requests and timers a 1 GB Roku holds to one run; the server's on-view budget per account is small (5 a second, 30 a minute) |
| A metadata language change drops every cached item, section, and grid, and Home re-reads its rows | Home reads its rows again when it next shows; library pages and pages under Settings keep their text until they are read again | Roku keeps no item cache; a library page reads its rows each time it opens |
| The AI capability is read again on every foreground and session refresh | Read once per server and profile in a session, by the first of Home, the detail page, or Settings | A Roku channel has no foreground event short of a relaunch, which reads it again (assumption AG-603) |

### 5.10 For You and Calendar

Both are tab pages and stack roots like Home (section 5.3), built from tvOS
at silo-apple `ec9278f8` (`RecommendationsView`, `CalendarView`).

- **For You.** Drawn as Home is (tvOS draws both with its Skyline feed):
  the hero over the rows in the bottom band, from
  `GET /api/v2/recommendations/discover` with Home's artwork widths. The
  answer holds every row with all its items and is never paged, so its rows
  are never dropped or loaded one by one; a failed image, or rows older than
  the signed URLs' lifetime, reads the whole answer again quietly, once per
  load. The server titles the rows ("Because you enjoy Crime", "Top Drama",
  "Profiles Like You Enjoyed"); as on tvOS, a row titled "For You" goes
  first, empty rows are left out, and a row of episodes shows stills. OK on
  a card opens its detail page. With no rows the page says "No
  recommendations yet" / "Watch or rate a few titles to build your
  personalised recommendations." with Refresh; a failed read offers Retry.
- **Calendar.** Under the bar, at the side inset:
  - the filter, Search's segmented control (section 5.6) with Following,
    Trending, and All (sent as `following`, `trending`, and `everything`),
    Following first;
  - the week strip, 90 px below: the previous-week chevron, the seven days
    Monday to Sunday as 88×96 tiles 12 px apart (the short weekday over the
    date, a dot when the day has events; white 6% at rest, the selected day
    white 14%, today with a white ring, the highlighted item `#EDEDED` with
    black text), the next-week chevron, Today while another week shows,
    and the week's month ("June 2026", from its Thursday) at the right
    inset;
  - from y 380, a row of posters for each day with events, titled "Today",
    "Tomorrow", or "Monday, June 9".

  The week is read with `GET /api/v2/calendar?start=&end=&filter=&timezone=`,
  Monday to Sunday in the TV's time zone, as an IANA name (section 5.9). A
  card shows the series' or movie's title over "S5 · E14 · Title",
  "Season 2", or "Movie"; up to two badges (PREMIERE, NEW SEASON, FINALE)
  as white pills down its top left, its air time as a dark pill at the
  bottom right
  (`air_at` on the TV's clock, else the network's `air_time`, in 12- or
  24-hour form as the TV's clock is set), and the monochrome 40 px check
  disc (`check_disc.png`, inset 12) when watched, matching tvOS
  `CalendarEventCard`.
  OK opens an episode's series with that episode selected, a season
  premiere's series on that season, and a movie itself.

  Down moves from the filter to the strip and from the strip to the
  week's first row; Up moves back, and from the filter to the bar. In the
  strip, OK on a day focuses its row (or the next day's with events),
  the chevrons move a week and select its Monday, and Today returns to
  this week and today. The selected day follows the focused card. An empty
  week says so for its filter: "Nothing from shows you follow", "Nothing
  trending this week", or "Nothing scheduled this week", each with tvOS's
  second line; a failed read offers Retry. Returning restores the week,
  the filter, and the focused card; after the player closes the week is
  read again quietly. A new day or time zone reads the week again when the
  page shows.

### 5.11 Requests

Built from tvOS at silo-apple `791b1e0e` (`TVRequestsPage`,
`RequestDetailView`, `RequestsFeatureStore`, `RequestMediaCard`,
`RequestDisplayState`, `RequestProgress`, `RequestErrorCopy`), with Android
TV at silo-android `bda6cbdd7` as the second reference, against the server's
contract at silo-server `f133b241f` (the admin's Discover layout, #3193;
cards that no longer request, #3094; `docs/architecture/media-requests.md`
and `request-discover-rows.md`). The pure decisions are
`source/requests/` (`state.bs`, `detail.bs`, `api.bs`, `cards.bs`,
`map.bs`), with specs in `tests/requests/`.

- **Gate.** Each page with the top bar reads `GET /api/v2/requests/status`
  as it starts, as it reads the personal lists' capability, and keeps the
  answer for the server and profile it was read for (`requestsUi`).
  Requests shows only when `requests_enabled` is true, `allowed` is true,
  and `state` is `available`; a missing `allowed` or `state` reads as off.
  A failed read keeps what was known. Notify Me needs `follow_supported`
  too. When an answer turns Requests off, the avatar menu drops its row and
  the Requests page closes the next time it shows; a request page whose action the
  server refuses with `capability_*` or `permission_denied` reads the
  status again and goes to Home if it is now off. Child profiles and
  quotas are the server's: a profile it does not allow gets `allowed`
  false, and a title over its rating ceiling is left out of every list.
- **The Requests page** (`RequestsScreen`, `nav.route.REQUESTS`), pushed
  from the avatar menu, is drawn as For You is (section 5.10) without the
  top bar, as tvOS pushes `TVRequestsPage`: the hero shows
  the focused card (its title, year and media type, TMDB rating or when it
  was requested, synopsis, and backdrop, with the request's status as the
  hero's badge), over these rows:
  - **Your requests**: the account's 50 newest requests
    (`GET /api/v2/requests/mine?limit=50`), in tvOS's order: in progress
    (pending, approved, queued, downloading, partly in the library), then
    needing the viewer (declined, failed), then in the library, newest
    first within each, without the cancelled. A card shows the poster and,
    under the title, a dot in the state's colour and the stage
    ("Pending", "Queued", "Downloading", "Partly in library", "Adding to
    library", "In library", "Declined", "Failed"). The row ends in See
    all, which opens My Requests, when the account has more. The row loads
    on its own, so a failed read leaves it out rather than failing the
    page; with no requests it is left out.
  - **The Discover rows**, from `GET /api/v2/requests/discover`, in its
    `row_order`. A title row (`tmdb_chart`, `tmdb_discover`, `tmdb_list`,
    `mdblist`) shows its `items` entry, up to 40 cards; a row without an
    entry or titles is left out. A card shows the poster (TMDB's `w342`)
    with the title and year under it, and a corner badge while the title
    has a request: a clock on amber (pending), an arrow on sky (on its
    way), a check on emerald (in the library), or "!" on rose (declined or
    failed). A row the server trimmed (`total_pages` over 1, or
    `total_results` over its titles) ends in **See all**, which opens the
    whole row (`GET /api/v2/requests/discover/rows/{key}?page=N`). A brand
    row (`studios`, `networks`, `genres`) loads its cards from
    `GET /api/v2/requests/discover/{studios|networks|genres}`: landscape
    cards with the brand's logo on its colour, or its name; OK opens its
    titles (`GET /api/v2/requests/discover/browse/{studio|network|genre}/{slug}`,
    a genre's movies). An unknown row type is skipped. A server without
    `row_order` gets its `items` in order.

  OK on a title or request opens its request page, or its library page
  when it is in the library and the server names the item
  (`library_content_id`). Options (*) on one of the viewer's pending
  requests offers Cancel Request (`POST /api/v2/requests/{id}/cancel`); a
  refusal shows as the notice line. While the page has nothing else it
  shows the spinner over "Loading Requests"; with no rows, "Nothing here
  yet" / "Use Search to find a movie or series to request" with Refresh;
  a failed read, the error with Retry. The rows are read again, focus
  staying on the same card, when the page shows after a request was made,
  cancelled, or confirmed elsewhere in the app.
- **Row page** (section 5.5's row page, `RowScreen`, `nav.route.ROW`): See
  all on a Discover row, a brand, and See all on "Your requests" (My
  Requests) open it with the row's title, reading page by page as focus
  nears the end. Discover rows and brands page by number: the row's
  `next_page` when it moves on and stays within `total_pages` (at most
  500), else the next page, reading past a page its filters emptied (three
  in a row at most); My Requests pages by cursor, 40 at a time, newest
  first. OK on a card opens it as on the Requests page.
- **Request page** (`RequestDetailScreen`, `nav.route.REQUEST_DETAIL`),
  read from `GET /api/v2/requests/detail/{movie|series}/{tmdb_id}`: the
  library detail page's hero (section 5.6) with the title, the content
  rating's chip, year, seasons or runtime, TMDB rating, and up to three
  genres, the synopsis, and "Directed by" or "Created by" (two creators).
  The card's text and backdrop paint it before the read. Below it the
  action row:
  - the primary pill: **Request** (one press; no seasons, quality, or 4K
    choice, so the server requests every aired season the library lacks
    and the qualities its policy gives); **Request Again** after the
    viewer's own request was declined or failed; **Requesting…** while the
    request is out; **Open in Library** once the title is there; else the
    status, which does nothing: "Requested · Pending", "Queued for
    download", "Downloading", "Partly in your library", "Declined ·
    <reason>", or why the title cannot be requested ("Request limit
    reached", "You can't request media right now");
  - **Notify Me** / **Stop Notifying Me** (`PUT` and `DELETE
    /api/v2/requests/follows/{media_type}/{tmdb_id}`) when another
    profile's request for the title is pending or on its way and the
    server supports following; the line under the row then says "We'll
    let you know when it's available." or "Notification turned off.";
  - **Cancel Request** while the viewer's own request waits for approval.

  The viewer's own request is read from `GET /api/v2/requests/{id}`: the
  request the title names (`request_id`, given only to the account that
  made it), or the one the card was. While a request is out and not in the
  library, the status strip shows STATUS (a dot and the stage's long
  label, with the reason or the qualities), REQUESTED ("Sep 24"), and
  QUALITY ("1080p · 4K"), over the four-step track Requested, Approved,
  Downloading, In your library. More like this lists the server's
  recommendations. A refused action shows the server's own detail (a
  quota's counts, a conflict), or the client's words for validation,
  Requests turned off, a lost connection, or a refusal; it shows on the
  line under the row. `POST /api/v2/requests` is never sent again after an
  answer that leaves it unsure (a lost connection, a timeout, a gateway
  error without a problem, an unexpected success status): the button says
  "Not confirmed yet", the line says "We couldn't confirm the request.
  Check My Requests before trying again.", and the title is read again; a
  read that shows the request releases the hold. An unsure cancel hides
  Cancel Request and says "We couldn't confirm the cancellation. Reopen My
  Requests to check it.". A title the server no longer has, or one over
  the profile's rating ceiling (404), shows "This title is no longer
  available".
- **Search** (section 5.6) adds a fourth segment, **Request**, while the
  server offers Requests: it searches `GET /api/v2/requests/search?q=&media_type=all`
  page by page, leaving out titles the library has, into the same grid.
  OK opens the title's request page. With nothing found it says "No titles
  to request match your search."
- **Images.** The server sends TMDB image paths; the client puts TMDB's
  image base before them (`https://image.tmdb.org/t/p/w342` for posters,
  `w1280` for backdrops, `w780` on the low tier), as tvOS, Android TV, and
  the web do. Brand logos come as full URLs.

### 5.12 Live TV

The server supplies the channel list, artwork and schedule. A scheduled
channel plays a library file. A live channel uses the server's HLS session.
Both follow the server's `docs/tv-api.md`. The Live page, both players, their
panels and the remote follow the Apple TV app 1:1 (silo-apple `3f6c57a6`,
measured from its code and captures at 1920x1080). The differences that remain
are at the end of this section, each with its reason.

**Entry.** The top bar shows a Live tab after Calendar only while
`GET /api/v2/tv/capabilities` answers `state: available` and `allowed: true`
for the acting profile. The client follows `allowed` and never counts
channels. Every page with the top bar reads it again, and so does the app on
each change notification (below), whatever screen shows. The answer is stored
once per server, account and profile (`tv.ui`) for the tab, Home's On Now rows,
Settings and deep links, and cleared when the account changes so a switch
shows nothing from the previous profile. A read that fails or brings no
capability document keeps the last answer and does not count as newer than an
earlier read. A profile that may not use TV channels sees no tab; a
`409 capability_disabled` on any TV read hides the tab at once and returns
the Live TV page to Home.

When the tab appears or disappears, focus stays on the current card or tab.
Focus moves only if it was on the Live tab, shifting to the selected tab. When
an open Home gains its first On Now rows, focus stays where it is. When
any read reports that access ended, whoever sent it, the Live TV page and any
scheduled channel player close (ending their sessions) and Home opens, with
focus on its content unless focus was in the top bar. If another page covers
them, they close when the viewer returns to them. When only live channels are
withdrawn (`supported_modes` without `live`), the live player closes and the
guide stays.

**Navigation.** The Live tab has no menu. The page starts with a row of pills:
Guide and On Now, which share a capsule, the filter and Search, with Clear
before them while a search or a filter is on. The view chosen is marked
independently of focus and stored locally in `silo.tv`. Down from the tab
reaches the view on screen. Back in the cards, the grid or the time button goes
to that pill, and from there Down returns straight to the same place; Back again
goes to the tab, or leaves a page opened from Home.

The filter opens a panel in the middle of the page: All and Favorites, the
visible collections, the server's groups with their channel counts, and
Collections at its foot, where each can be hidden. The choice in use has a check.
Closing a panel returns to the button that opened it.

Search is a page of its own (`TvSearchPage`). What it finds follows the typing in
three rows: Channels, by name, call sign or number; On now, by the program on
air; and Later, by a program that starts within a day. A row holds up to 24
cards. A card of the first two plays its channel, and one of the last opens the
guide at that program. A button below applies the search to the page's own view.
Where the page is filtered, two more buttons choose between that filter and All.
Clear search and Cancel are at the top right. Back discards the search. A search
takes up to 200 characters, by text or voice. While the server is still reading
what is coming up (`search_partial`, a few seconds on the first search after a
quiet time) an empty result says "Checking program titles…" instead, and the
search is asked again every 1.5 s, for half a minute at most
(`components/tv/searchCheck.bs`; the same in the player's channel list). When a
link, a phone or a Watch Party puts another page over this one, an open panel or
the search closes, so the page comes back with focus on its content. Clear search
keeps the current filter, and Clear filters restores All. The page keeps the
focused channel when it belongs to the new results.

**Panels.** `TvSheet` draws them all, by kind (`theme.tv.sheet`): the filter, the
time, a menu beside what is in focus, a program's details over black, and the
collections as a page. `*`, or OK held for half a second, opens the menu: Watch
channel, Program details and the favorite toggle. OK therefore acts as it is let
go on the guide and the cards.

**Channel branding.** A channel is known by a square tile wherever it shows:
on a card, in the grid's channel column, in the hero, and in the player's
banner and channel list (`TvChannelTile`). The tile is the logo an
administrator uploaded or its source names (`logo_url`, decoded at the tile's
size) on the channel's colour, or, without a logo and until one has loaded, a
monogram from the channel's name on that colour. Dark logo art (`logo_tone:
dark`) gets a white tile once it has loaded, whatever the colour, as on Android
TV. A logo that does not load, as while the server still fetches it, is asked
for again after 3, 6 and 12 s. The server sends the colour as one of
eleven names; `source/tv/brand.bs` is the one place they become this app's
colours. Indigo, purple and slate, and the neutral tile of a channel with no
colour, stand close to the black page and get an edge in a lighter tint. An
unknown name reads as none.

Behind a channel's logo or initials, where a card, a program's details or a
search result has no picture, stands a plate in a gradient (`ChannelPlate`): the
channel's colour, else the strongest colour of its logo, else one of the ten
picked by the channel's name as Apple and the web pick it. `LogoTints` downloads
a logo once, without credentials, and `LogoTintTask` samples 24 by 24 of its
pixels with the formula the ambient wash uses (`catalog.palette`). The guide's
header uses the channel's colour or slate, as there.

**Program marks.** A program has at most one mark after its title: Live for a
broadcast as it happens, while it is on (`is_live`), else Premiere
(`is_premiere`), else New (`is_new`). `source/tv/mark.bs` has the rule and
`components/tv/programMark.bs` draws it: on the cards here and on Home, on the
program in focus and its details, in the player's channel list, and
beside the live player's title. A long title gives way to it. A
guide cell shows it only when the whole title fits as well. The live player
never adds Live to a title, since its own mark says that of the picture. The
audio guide says the mark after the title. Scheduled channels have none.

**On Now.** Four cards to a row, two whole rows on screen. A card has the time
left and a play sign on its picture, the progress along its lower edge, then the
station with its number, the title, up to two lines of facts, and what follows.
In focus the whole card is white and a little larger. When a search matches a
program still to come, the card names that program and its time instead, on two
lines if needed. An off air card shows the reason in place of a program and omits
the play sign. Cards use the catalog backdrop, a fitted poster or a program image.
Focus on another visible card only restyles the previous and current selection.

**Held keys.** A held direction keeps moving in the cards, the guide, the
channel list and the sheets: a repeat after 0.4 s, then every 0.1 s, by two
and then four rows as it goes on. Rewind and Fast Forward move the cards, the
channel list and the sheets by a screen. Roku sends an app one press and one
release for a held key (AG-76), so one shared Timer repeats it
(`components/tv/keyRepeat.bs`). The next repeat is timed from the end of the
last, so a slow Roku scrolls at the pace it can draw. It stops when the key is
released, when another is pressed, when focus moves, when the screen closes,
after 20 s, and when something of Roku's own comes up over the app
(`appFocused`): the release may never come then (AG-670). After such an end
the list stays where it is, and the player tunes and seeks nowhere. A volume
press on the remote releases the held key, so it counts as letting go. A held Up stops at the first row; only a new press leaves the list.
In a lineup read in windows, focus waits at the edge of the part read so far,
and a page that could not be read is asked for again after two seconds.

**What a channel can show.** The server's optional members change the words.

- Time no guide listing covers (`listing: none`) says "No listings", dimmed,
  without a day, times, "On now", a time left, a bar, or what follows: the
  server fills it with whole days of its own.
- A channel marked `unplayable` stays in every list, dimmed, with "Can't be
  played". OK still asks the server, whose mark may be out of date.
- Gaps and time without listings are not counted as short programs.
- A run of short programs (a `block` cell) reads "12 short programs" with the
  run's own times. OK plays the channel while the run is on.

- The cards and the station list hold a moving window of 100 channels
  (`GET /tv/on-now`, `GET /tv/channels`), placed by the answer's `position`.
  With 24 entries left, a read fetches the next overlapping window using
  `offset`. A station outside the current window, as one carried over from
  the Guide or a rebuilt page, is located with `around`. Guide blocks
  start at the same offset. A manual focus move cancels an outstanding jump.
- A refresh keeps the cards until its answer, and focus on its channel. One
  that fails leaves the cards; a first load that fails offers Retry.
- It is read again on `tv.guide_changed`, on `tv.collections_changed` with
  another revision, on a reconnect's snapshot, and when the earliest program
  a card on screen names has ended (or, on a silent channel, what follows has
  started), at most every 20 s; cards that name no instant are read again
  every five minutes. The ten-second tick that checks this also moves the
  bars.
- The renderer pools twelve cards, with a large and small station mark
  per card. Posters decode to the size of their box. Pictures are
  asked 412 px wide, which the server answers with its 1280 px file; the low
  memory tier asks for the 300 px file, decodes it at that size, and
  stretches it. The cards' and the hero's pictures and logos are let go when
  the other view takes the page and when the player covers it, and drawn
  again on return.
- No ThumbHash placeholder is decoded: until a picture arrives, and for a
  program without one, the card shows a flat tile in the channel's colour.
  Decoding a hash to a texture costs a node and a bitmap a card on the render
  thread for a blur that a ten-foot screen shows for a fraction of a second.
- Arrows move through the cards. Up from the first row, or from a page that a
  filter or a failed read left empty, goes to Filter.
  OK watches the channel: a card is what the channel shows now. Play opens the
  program's details, and `*` or a held OK the menu. Details show the summary's
  overview at once; the server cuts that to 280 characters, so the catalog
  item is read for the whole text.
- Not drawn: a third genre (two fit a card's line with the year).

**Full Guide.** The focused program's text sits to the left of a picture. A
half hour ruler and channel column stay in place while six rows and the top of a
seventh show two and a half hours. The first time of another day has its date. A red line tracks the server clock behind the programs, as on Apple TV:
it shows between cells and through their fill, never over a title or the cell
in focus. Beside a channel nobody can play the hero says "Can't be played". Time
without a program has no badge and no times, and on a scheduled channel with
nothing on now and nothing to follow it says that it starts by itself. The hero gives the channel, time, title, available details, an
overview when space allows (two lines when nothing follows) and the following
program. It uses the summaries the guide page carries (`include=summary`),
and the schedule's own text on the low memory tier, which reads the guide
without them. A live program without a summary has its description only in
`GET /tv/programs/{id}`: the hero reads it after focus rests on the program
for 0.3 s, and drops the read if focus moves on. The page keeps up to 200
for the hero and program details, then starts over, and an empty line holds
the place while one loads. The picture has rounded corners where the cards' pictures do. A
program cell is text only on every channel, as on Apple TV, so the rows match
and the title has room. Pictures show in the hero, program details and On Now.

- The grid is the app's own, not Roku's `TimeGrid` node: `TimeGrid` places its
  now-bar by the device's clock and writes its times in the device's zone,
  where the guide places the marker by the server's clock (`server_time`,
  corrected for the time since the answer) and may show another zone; it has no
  untitled unavailable blocks or episode lines; and the app's own grid runs
  under the headless tests. Rows and tiles are pooled: the node count follows
  what is on screen, at most 36 tiles a row (three hours of five-minute
  programs), never the lineup or the schedule. As on Apple TV, programs under
  five minutes that stand side by side are one cell ("5 short programs", a run
  the server grouped counted by its programs): Left and Right pass it in one
  step, and its details have its own times. A tile under 110 px, about twelve
  minutes, has no text.
- Data is read lazily. The lineup (`GET /tv/channels`, with the filter) gives
  the rows at once. The guide is read in six-hour blocks, 25 channels a page,
  only as far as the viewer is near (the rows on screen and eight more), a
  request per block at a time, in ApiTask, whose map step hands the render
  thread compact rows with whole-second times. Each page's `end` is read: a
  page the server cut short in time is continued by a new request from that
  `end`, joined row by row. `400 invalid_cursor` starts the block again, at
  most three times, and reads the lists again. At most the blocks in view and
  their neighbours are kept, plus the block holding now while focus is on a
  channel.
- Focus follows the channel ID and instant. Up from the first channel reaches
  the clock. Down goes to the first channel, Right to its program, and Left
  from the first visible program back to the channel. OK on a channel or
  current program watches it. OK on another program opens details. Play opens
  the details of the program in focus, and on a channel those of its current
  program. Both also open details for time with nothing scheduled and for a
  run of short programs, which have a title and a time. On a channel the hero
  names what is on now, whatever time the grid shows; the block holding now
  is read for that. Rewind, Fast Forward, Earlier and Later move three hours.
  The clock's button says Now, or the time the grid starts at, led by the day
  unless that is today, in a size that fits the channels' column.
  OK on the clock opens Now, Earlier, Later and Cancel. Cancel
  or any choice returns focus to the clock. Replay or selecting Now jumps to the current
  program. Its selection advances when the program changes, including within
  one half hour.
  Choosing a past or future slot keeps that instant selected.
- A shelf on Home and a link to a channel open the page with their own view
  and filter. Those last for that page; the view and filter the viewer chose
  for the tab stay as they were until the viewer picks one there.
- The first load focuses the channel this device watched last
  (`tv.last_channel`), else the first; a channel that is gone falls back to
  the row in its place. In a lineup longer than a page nothing shows until the
  settings name that channel and the part of the lineup around it is read, for
  ten seconds at most.
- Program details show the channel's tile, "On now" and a progress bar while
  the program is on, what follows it, and its picture (or, without one and
  until it loads, the channel's plate). The bar stays where it was when the
  details opened.
- The details show the summary's overview at once, with Watch channel, the
  favorite toggle and Open in library, then the catalog item's whole
  description (the summary names the item). For a program read without a
  summary they show what the guide knows, then read `GET /tv/programs/{id}`
  for `media_item_id` and then the item. A program without an item shows the
  description from that answer, if it has one. A failed item read leaves the
  summary's text.
- Favorites (`PUT`/`DELETE /tv/favorites/{id}`) show at once and are put back
  if the write fails. A collection is hidden in the
  Collections list, which reads `GET /tv/collections?include_hidden=true` and
  shows or hides each. After the profile's own write the lists are read once.
- Time zone. Roku has no time zone database: `roDateTime` converts to the
  device's zone only. Times show in the device's zone while `tv.timezone` was
  never set (its settings `source` is `default`) and when it names the
  device's own zone. Any other zone is shown by `utc_offsets`, the zone's
  offsets from UTC the server sends with every guide page: the lists of the
  pages held are joined into one table, and an instant takes the last entry
  not after it, so a daylight saving change inside the view and offsets that
  are not whole hours read right. A small line names the zone. There is no
  control for `tv.timezone` on Roku.
- Whole seconds. The guide's instants are whole epoch seconds, an Integer.
  They are never made with `Int` of a Double: a Roku's `Int` takes a Float,
  whose 24 bits round a count this large to a multiple of 128 seconds (found
  on a Roku Ultra, where a program starting 18:21:00 read as 18:20:48; the
  headless interpreter keeps the Double, so only a device shows it).
  `tv.time.secondsOf` floors milliseconds exactly, and a guide request's
  instants are written from Integers.

**Change notifications.** While a profile is open the app keeps one connection
to the events socket (`AppSceneEvents.bs`, `EventsTask`), for the `user_state`
and `tv` channels. It is the only one: Home, the guide and the channel player
hear their changes from it and open none of their own, so a Roku with little
memory never holds two. A Watch Party's room has its own socket. The connection opens five seconds after a profile opens, clear of Home's
initial reads. Each time it closes, it reconnects after 1 s, backing off by
doubling up to 30 s. A borrowed phone profile opens no connection.

Every `tv` frame but `tv.session_ended` triggers a new capability read:
`tv.guide_changed`,
`tv.collections_changed`, and the snapshot after each connect (which covers
changes while disconnected). Any frames arriving during that read queue one
follow-up read after it finishes. On a Roku without `roWebSocket`, or while the
connection is down, the capability is read every two minutes instead. A server
that refuses the `tv` channel gives Home its watch state as before, and pages
with the bar read the capability when they open. When several reads overlap, the
answer to the last one sent counts.

The guide and the channel player also answer the frames: on a snapshot or
`tv.guide_changed` the guide's blocks are read again, the lists too when the
revision differs or is null; `tv.collections_changed` with another revision
reads both; a burst is answered by one reload, 1.5 s after its first frame, and
a guide read in flight is never cut short unless the lineup itself changed. A
connection that was already up when the guide or player opened sends no
snapshot then, since what they read is newer. They skip their first snapshot
only when it arrives within 10 seconds of opening and matches a revision they
already hold. A reconnect reads the guide and tunes the channel again, also
while a program plays. The server's echo of the profile's own write, a
`tv.collections_changed` within 3 s of it, is ignored while the new revision is
unknown. Once the reload gives a revision, a different named revision triggers
another refresh even within those 3 s. A `tv.guide_changed` in that time is
always answered, since the server can fold a schedule rebuild into it with the
revision the write's own reload already brought. In the On Now view the same
frames read On Now again in place of the guide's blocks. On a Roku without
`roWebSocket`, or while the socket is down, the lineup's revision is polled
every 60 s instead while the guide or a channel is open; a schedule rebuild
does not move the revision, so each poll also reads the guide's blocks in view,
or On Now, again, the rows on screen staying until the new ones arrive. The
player polls with its read of the program after this one. It tunes again when
that brings another revision or a `404`, as for a channel taken from the
profile, and with every poll while nothing plays. A guide page that fails keeps
the rows the block showed and is read again on the 10 s tick. The guide keeps
the lineup it has during a failed refresh and retries after 5, 15, 30 and then
60 seconds. A `409 capability_disabled` on a TV read hides the tab and closes
the channel list. Scheduled playback stops, the guide releases any live
session, and Home opens.

`tv.session_ended` is for the live player alone and reads no capability. When
it names the session on screen, the player acts on its `reason` at once, as
on the `end_reason` from a heartbeat's `410`. For an unfinished start it
reads the session, which alone says why it was refused. A session held for a
refused change is forgotten. Any other session is ignored.

**On-screen logo.** A scheduled channel can show its logo over the picture
(`on_screen_logo`, the server's `docs/tv-api.md`, "On-screen logo").
`source/tv/onScreenLogo.bs` has the timing and the place,
`components/player/PlayerChannelLogo.bs` applies them, and `OnScreenLogo` is
the one Poster drawn. The channel list and the guide show none.

- Position and visibility are recomputed on every position report (twice a
  second on Roku), so the logo needs no Timer of its own. The node is created
  only when the channel has a logo and the viewer has logos enabled. The image decodes at the size it is
  drawn at and stays while the same image comes back with a new signature.
- The logo comes with the player's read of what the channel shows, at each
  program and when the lineup changes, so an administrator's change reaches
  whoever is watching. The viewer's setting is read with it.
- The tune-in showing starts once the image loads and no controls show. It runs
  once per channel visit.
- The file's markers are kept for the logo alone (`m.fileMarkers`): a channel
  still offers no Skip button and draws no marker bands.
- `anchor: picture` uses the display aspect ratio of the file's video track,
  else the size in the plan. The Video node reports neither.
- Over HDR and Dolby Vision, as the plan's `dynamic_range` says, the logo's
  colours are darkened to Logo brightness in HDR (section 5.8.1). Its opacity
  stays the administrator's.

Where Roku differs from Apple and the web:

- **Under subtitles.** The logo is under the subtitles Silo paints. It is over
  the ones Roku draws: the Video node draws them itself, and SceneGraph has no
  place between a node and what that node draws. They meet only where a long
  line reaches the logo's corner.
- **White.** The server has no white copy of the image, and `blendColor` only
  multiplies, so a dark logo would stay dark. `MaskGroup` could cut a white
  rectangle to the logo's shape, but does not clip on a Roku without OpenGL.
  `WhiteLogoTask` turns the pixels white instead, once for each image: the
  image is downloaded without credentials, rewritten off the render thread and
  drawn from a file. An image Roku cannot decode this way is omitted.
- **No shadow.** Apple and the web put a soft shadow under the logo, which would
  need a second image. It fades for a second, or 0.2 s when the controls
  come, as on Apple TV.
- **Settings.** There is no Match Frame Rate or Match
  Dynamic Range switch: the client leaves the display mode to Roku's own
  settings.
- **Memory pressure** stops the prefetch lane, blocking the reads a logo depends
  on, so a program that starts under memory pressure shows no logo.

**Watch Party.** A viewer in a room must confirm leaving before a scheduled
or live channel can play. Cancel returns focus to the guide. A change of
viewer, room or page discards the pending choice.

**Live playback.** A channel with `mode: live` uses
`POST /tv/channels/{id}/session`. The player identifies the installation,
uses a stable player ID, names the playing session on a switch and asks
for at most five minutes of timeshift. Only the returned master on the
configured server is given to Video, with a separate HTTP agent. The
session is read every second while `starting`, and heartbeats continue during
pause and browsing. With a zero timeshift window there is no rewind, and a
pause goes on at live.
Closing stops the session. The scene releases one that arrived after the
guide was destroyed. `components/screens/tv/SurfSession.bs` carries this out by
the rules in `source/tv/live.bs`.

- **Trouble.** What is buffered plays on. Once the picture stops, it dims and a
  card in the middle says "Reconnecting to the channel"; the remote still works.
  "Tuning…" stands there, on black, until a channel's first picture.
  An answer that does not come is asked for again after 4 s, or 8 s for a start,
  and the card shows only after the second one is lost. The
  player tries again after 1, 2, 4, 8 and then every 15 s, never sooner than
  the server's `Retry-After`, and at once when the network returns. When the
  events socket connects again the wait ends too, with one try for each
  connection, and the waits after it stay as long as they were. A session
  that is gone (`expired`, `ingest_ended`, `upstream_lost`, `server_stopping`,
  `source_changed`)
  is started again at live, at once: the server has just answered, and the
  waits are for one that does not. Only a new session that ends as well waits.
  After ten minutes without a picture the player stops, says whether the
  server or the channel did not answer, and offers Try again. A first start
  that is told to wait says that the channel is not answering, and waits.
- **After a stall** the picture goes on as soon as Roku says it can. Android and
  the web wait for 5 s of video when a channel stalls again within 5 minutes;
  Roku must not. It keeps 18 s
  between the picture and the end of the playlist, and gets there by itself: a
  channel that was just opened plays closer than that, and jumps back at its
  first stall to video it still holds. Further back it loads 10 to 20 s before
  it says `playing`. A pause on top only made the stop longer (AG-671).
- **Stall totals.** Where the TV capability says `live_stall_reports`, the
  heartbeat carries `stall_count` and `stalled_ms` since the session began, with
  the stall going on and without any shorter than 0.25 s. An older server would
  refuse the whole heartbeat, so it gets neither.
- **HEVC.** Where the TV capability says `live_hevc`, a start asks for the
  channel's own HEVC: a Roku whose decoder probe proves both Main and Main 10
  sends `video_codecs: ["hevc"]`, the smaller of the two proven sizes, HDR10 and
  HLG where the output is known to show them (never Dolby Vision, which can play
  green over HLS), and the viewer's `playback.max_bitrate_kbps`.
  A decoder that takes 4K at 30 frames only counts as HD. `LiveHevcTask` probes
  for each start, and a changed screen (its size or HDR) voids the last answer. A start waits at most 2 s for the probe
  and the limit, then takes H.264. A start sent again is the very same.
  - A Video error, an end, or 30 s of buffering before the session's first
    picture can mean that Roku can't play the channel's HEVC. The session is
    read first. Only when it is ready, and its player is given HEVC, does the
    channel start again as H.264, naming the old session; HEVC is then left out
    until the viewer picks the channel again. A session that is reconnecting,
    has ended or can't be read goes on as after any other failure, and so does
    one that has shown a picture. An error that Roku puts down to a request that
    failed or timed out says nothing of HEVC either. A channel whose HEVC has
    played before in this player is loaded three times more first.
  - When the screen changes to one that shows less than the session's start said,
    the channel starts again with what is true then, naming the old session. A
    paused one keeps its place.
  - While the limit can't be read, the one read before on this page counts. When
    there was none, the start takes H.264 without a wait. A read that went out
    or failed while the server was away is sent again before the start.
  - A refused start is handled as any other. While a channel's HEVC rests, the
    server gives H.264 on the same start.
  - A Streaming Stick Plus (3830R, Roku OS 16.0.4) plays such a playlist, fMP4 with
    its sound in a playlist of its own.
- **Final answers** are not tried again: a stream limit, a stream the server
  cannot play, a repeating clip, an administrator's stop, a replaced session,
  a change of access, sign-in or profile, and any end this version does not
  know. The panel gives the reason, and Try again where another try can
  help. As on Apple TV, Try again is omitted and Channels is selected for a
  stream the server cannot play or whose source it refuses, conversion
  turned off, a channel that is gone, and a change of access, sign-in or
  profile. The server's own `detail` is never shown.
- **Changing channel** works at any time: while a channel opens, with the
  controls up, and after a failure. The new start is sent at once. The last
  session that was `ready` is named as the one to replace, whether or not
  its picture had shown, and is kept alive until the new one is `ready`; an
  unfinished start is released. If the new channel is refused, at once or
  after `starting` (`refusal` on the ended session), the player goes back to
  the one before, starting it again if the server had to close it, and a
  card names the requested channel and says why. The same goes for a
  scheduled channel: its own player opens again with the card, unless
  nothing was playing there either, and steps count from the refused channel
  as below.
- **Starts that overtake each other.** A start without an answer (none in
  time, or a proxy's) is sent again with the same `attempt_id`, and so is one
  still out when the network returns. All of them give one session: the first
  good answer counts, and the player never releases a session that is on
  screen or held because another answer brings it again. A session that ends
  as `replaced` within 10 s of the viewer's own change, or within 65 s of
  one that left a start unfinished, was ended by this player: its channel
  starts again, up to three times. A start let go without an answer, with
  none sent since, is asked for once more in the same way, and the session it
  gives is stopped. Going back after a refused change counts as
  a change. Any other `replaced` is final.
- Up and Down over the picture, in the guide's order (Down is the next channel),
  the channel keys, or the arrows in the controls, count presses and tune the channel they
  reach 300 ms after the last. The neighbours come from the profile's full
  lineup, read with `around` as soon as a picture shows and then page by page
  with `offset`, ahead of a held key and across the lineup's ends. From a
  channel that is not in the lineup, as one the profile hid, the next channel
  is the lineup's first and the previous one its last. What was
  read is kept until the lineup changes, so a press names its channel at once;
  a page that brings nothing new is not asked for again for two seconds. A
  held key names the channels it passes and tunes nothing until it is released.
  After a refusal the presses count from the channel that refused and pass
  over the one still playing, so one dead channel never blocks the way, until
  a new channel plays, the viewer picks one another way, or a minute passes.
  After a press on an arrow in the controls the selection stays on it, also
  from a scheduled channel to a live one and back: there OK repeats the step
  until the picture, which brings the controls with the arrow selected. The
  new channel's name shows from the press to the picture, and presses made
  while one player closes count in the next. Without
  a connection the change is kept: the controls say "Reconnecting to the
  channel" with the new channel's name, or without one while it is not known,
  and the channel is tuned when the server answers. Scheduled channels step
  the same way (`components/tv/channelWalk.bs`). In a lineup with no other
  channel the arrows are left out.
- **Nothing the viewer paused plays again by itself.** A session that ends
  during a pause is not started again until Play, however it ended, unless
  the viewer may no longer watch it (`access_changed`, `profile_changed`,
  `signed_out`): then the picture goes, and there is no Play. Neither is
  one that Pause meets while the channel is being brought back: what is left
  of the buffer, or the last picture, stays, the tries end, and a session on
  its way is released when its answer comes. The same goes for a paused
  picture that Roku loses. So a paused Roku holds no stream without a picture
  behind it. Play starts the channel at live and says why, or shows why the
  server refuses. Pause while a rewind buffers keeps the session and stops the
  picture once it is there.
- **Leaving closes the channel.** A channel is on only while its player is
  on screen, live or scheduled, and nothing plays behind the page (Apple's
  silo-apple#1661). Back, Close and the player's Guide button all stop
  the stream and release the server's session at once. Focus returns to the
  last watched channel, including after channel changes in the player and
  when the page must load another part of the lineup for it. A channel the
  profile hides from its lists (`listed: false`) is in none of them, so the
  page keeps its place and does not ask for one around it. When the page's
  filter leaves the channel out, the server answers 404 and the page reads
  its own place again. Back and Close keep the page's view and time; the
  Guide button opens the guide on that channel, at now. Watching the
  channel again tunes it again. A phone's Stop closes a live channel as Back
  does. While the picture plays with the controls visible, Back hides them
  first, as on Apple TV. While a channel is paused, tuning or failed, Back
  leaves at once.
- **The remote.** After a tune the channel's banner shows for four seconds and
  leaves the remote with the picture: Up and Down change the channel, Left lists
  the channels, Right or OK opens the controls, and Back closes the channel. The
  controls hide four seconds after the last press, but not while the channel is
  paused or a moment is being picked, nor with Audio Guide on. Their row is Skip
  back, Pause, Skip forward, Go to live while behind, the channel arrows, Full
  Guide, Channels, Captions where the stream has any, and Close. A button that can
  do nothing now is dimmed and keeps its place. Pause is selected first, or
  Channels while nothing plays. Guide is never preselected, since pressing it
  closes the channel. A failed channel has Try again where Pause was, and Up and
  Down still change it.
- **The rewind bar** stands above that row: Up reaches it and Down returns. Left
  and Right move by the profile's own steps. Presses add up into one seek, sent
  0.6 s after the last. OK opens the bar, and a held Left or Right runs along it
  at up to 32 times (`playback.controls.stepRate`); then nothing seeks until OK,
  and Back drops it. The label over the knob says how far behind live it is.
- **Channels** opens at the playing station with the picture beside it.
  The waveform marks it independently of focus. The channel list uses the
  page's filter and search, including on a visit from Home, and a filter or
  search chosen in it becomes the page's afterwards. For a channel not in
  the channel list, it opens where the page was. The times of programs a
  search found are in the guide's zone. Left from a row reaches the filter
  and search controls. Search opens the native keyboard and moves the
  results below Roku’s keyboard notice. Clear empties the field for another
  search, Cancel ends the search, and Done returns to the picture.
  The filter's panel also offers up to seven stations watched before this one,
  live and scheduled, during the visit. They are forgotten when
  `lineup_revision` changes, since a station among them may be hidden or gone by
  then.
- Audio Guide says the channel and its program after a tune, each channel
  named by a step, and after a rewind the distance behind live that the
  controls show. Nothing is said twice in a row, and a button that shows by
  itself waits until the current speech ends.
- Rewind, Fast Forward and Replay move ten seconds on the rewind bar, whatever
  has focus. Every seek is kept inside the session's window, and
  the controls show how far behind live it lands. Live is where the load
  started: `live_offset_seconds` from the playlist's end on an uneven source,
  whose playlist grows in bursts, else Roku's own live point. Between two
  bursts the end comes nearer by itself, so on an uneven source a pause or a
  rewind lasts until Fast Forward reaches that point or the viewer goes to
  live. A first position more than 25 s from it does not count as live. On any
  other channel Fast Forward to the end is live where Roku lands, up to 25 s
  from it: about 18 s once the playlist holds more, 5 s at a fresh start. While
  it plays from its buffer, Roku reads no playlist and `duration` stands
  still, so live is counted on by the clock: the controls say how far behind
  that it is, Rewind stops at what the server still has, also when a
  moment picked earlier is no longer kept, and Fast Forward past
  the end Roku knows goes to live. Replay means the same on scheduled
  channels.
- A pause that outlasts the window goes on at the earliest moment the channel
  still has, and a line says so, as on Apple TV.
- `*` offers Roku's caption modes, which are the TV's own setting. A Roku TV
  opens its own settings instead. Roku draws captions over the app, so while
  the controls show `captionRenderArea` moves them above.
- Roku starts HLS at its safe live point using a PlayStart beyond the
  window. PlayStart hides the playlist's `#EXT-X-START` (AG-153), so for an
  uneven source the session's `live_offset_seconds` gives the same distance,
  sent as a negative PlayStart. It includes the extra seconds of Settings ›
  Live TV buffer, which the server adds when a session starts. Go to live
  reloads the master of the same session. The decoder retains a buffer, so this
  point can trail the last advertised segment. The system video plane is absent
  from developer screenshots.

**Scheduled channel playback** uses the library player (`PlayerChannel.bs`,
entry params `{ channel: { channelId } }`). The tuner (`source/tv/tuner.bs`, the web
client's as a reducer) asks `POST /tv/channels/{id}/tune` and names a play for
each program; the player starts each play once: the catalog item from the
tune's `media_item_id` (from `GET /tv/programs/{id}` when the tune names
none), its watch projection, then `POST /api/v2/playback/start` with
`origin: "tv"`, `progress_persistence: "client"`, the device's full
capabilities, and `start_position` = the tuned position plus the time since
the tune's answer.

- **Version.** The tune names the file the schedule was built from. Auto or the saved quality picks from the same edition's versions within 5 s of
  that file's length (`playback.intent.channelVersion`), falling back to the
  scheduled file if none fits. `allow_alternate_versions` is omitted so the
  server can play another version when the device cannot play that one. If the
  chosen file is missing on disk (`404`), the player falls back to the
  scheduled file once. A Watch Party and a
  start from a phone or another screen keep their exact file.
- **A version of another length** ends with the slot, as the server starts it:
  a longer one joins further in, and a shorter one that is not due yet starts at
  once and ends early. The channel's position shifts by the length difference for each version that
  plays, including after a replan (`tv.tuner.play`). Go to live, the seek
  limit, retries and restarts all follow it. Go to live in a
  version the channel is already past waits for the next program. An older
  server accepts these starts too but does not move the position. Roku then
  seeks back to the channel's position when the version is shorter; a longer one
  plays behind it by the difference.

- A channel just opened or stepped to keeps its card, with its name, the
  program and the channel buttons, until its first picture, as on Apple TV.
  The next program on the same channel shows none. A change of channel shows the
  card at once. Why a live channel was refused stands in the middle of the picture
  for eight seconds.
- One program follows another by one road. The slot's end and the file's end
  lead to the same tune, asked once; an answer for another channel or a play
  that is no longer wanted is dropped; the session playing is stopped, with
  its stop job, before the next start (the road Up Next's next item takes).
  A file that ends more than 5.4 s before its slot shows "Nothing playing right
  now" until the slot ends; within that the picture holds. A source that stops
  well short of the file's own end is no end: the program starts again at the
  channel's position, on the ladder of a failed start below. Due times are
  checked against the wall clock at least every 30 s, and a Timer that fires
  45 s late (the device slept) checks the channel again, as the network's
  return does; a program still on air keeps its player and position.
- A tune that answers 404 shows "This channel isn't available", reads the
  lineup around the channel again for the next and the previous channel, and
  asks again when the lineup changes.
- While a channel tunes, the card shows its tile and name, its current title
  when the guide or On Now has read it, and the same buttons as the cards
  below. The arrow that chose the channel stays selected, else Channels.
- `unavailable` identifies the station and tunes again after
  `retry_after_seconds`. Channels starts focused. Left reaches Guide,
  then the next and previous station buttons when another station is
  available. Back returns to the page that opened playback.
  Guide is selected instead while the next program is more than ten
  minutes away, until the viewer moves. On a card with nothing to play before the next program ("Nothing playing right
  now" or a refused program), a line from the channel's On Now item names that
  program and when it starts (including the day unless it is today). Where the
  card would say "The next program starts soon.", this line replaces it.
- A refused program shows the reason above "The channel continues with the next
  program.". If the server answers `no_alternate_version` and every version of
  the title is 4K, the card says it is only available in 4K and 4K transcoding
  is off; otherwise it shows `terminal.message`, as for a title.
- A start the server or network failed shows "Can't reach the channel" and
  is tried again after 5, 15, 30, then 60 s; a refusal waits for the next
  program. The next program's start keeps that same wait after the failure,
  under the tuning card, so a channel of short failing programs does not
  ask the server faster and faster. A picture or another channel resets the
  waits. When the event connection or the network comes back, the wait ends
  5 s after the last try, so a connection that comes and goes causes no
  more than one start in 5 s. There is no full-screen error in channel mode,
  and the channel keys work under every card.
- A start the server answers `503` (its storage is away) is replayed by the
  session's own retries and then on the same ladder, and so is a replan that
  ends in `source_unavailable` with `retryable: true`: the channel is not
  left. A session the server lost (a restart, a reaped session) starts again
  from the play's own request, so with `origin: "tv"`, client-owned progress
  and the version that was playing; nothing is written for the title.
- **Reading ahead.** Eight seconds before a slot ends (or immediately if less
  remains), the player reads the watch projection of the program following it
  without a gap (named by the channel's On Now item) in ApiTask's prefetch
  lane. No second
  session starts. The tune at the boundary still says what plays, and uses that
  read only when the slot, channel, catalog item, tuned file and viewer match and
  it is at most 30 s old; otherwise the projection is read as always. A channel
  change, the end of playback or a schedule change cancels it, and so does
  memory pressure, which empties that lane.
- A new play starts only after the server answers the previous session's
  stop, so an account limited to one stream is not refused on a quick
  channel change. If a start is still in flight when the channel changes,
  the player waits for it and for the stop of any session it returns. A
  start not yet sent is dropped, and nothing waits for it. Meanwhile, the
  player tunes and reads the next program, and computes its start position
  after the wait. A further change drops the waiting play at once. A stop
  that fails or has no answer within 15 s ends the wait: the server then
  decides whether to admit the stream. A program that ends during the wait,
  while its watch projection is read, or before its start could be sent, is
  not started; the tune at the slot's end says what plays. The wait outlives the player that sent the
  stop (`components/tv/streamStop.bs`), so it also covers opening a channel
  right after leaving another and switching between a scheduled channel and
  a live channel. It covers every session the player knew, including a live
  one held for a refused change. A live start without an answer when its
  player closes counts too, until it is answered and its session stopped,
  but not for another live start: the server ends one player's unfinished
  start for its next. A title that starts over a channel, as from a phone,
  waits for the channel's stop, or for its start that is still out, for 2 s
  at most. A start with no clear answer (no response, or a `5xx`) holds up
  nothing: the next program, another channel and Back go ahead at once, and
  the request task replays the start and stops the session it finds.
- Pause and rewind are allowed. No seek passes the channel's position, on
  any path: the one function every seek reaches clamps it (remote, voice, a
  phone, a chapter), and the controls stop a skip or scan there. A viewer
  more than 20 s behind sees Go to live among the controls. A pause lasts
  across programs, as on Apple TV: the next program opens paused at its
  first picture with the controls shown, and Play joins the channel where it
  is by then, or resumes from a place the viewer chose in that program. Play
  before the picture, Go to live and another channel end the pause.
- Scheduled files use the library transport, with a red mark where the channel is
  now and what has yet to air dimmed. The controls open on Play/Pause. Above the
  title stand the station, the program's time, Live while the picture is, and
  what follows.
- The channel list advances on its own: when a visible program ends, its row
  shows the following program from the same read, and the tuned channel's row
  follows the program the player shows. A program end triggers a refresh at
  most every 20 s; otherwise the list refreshes every 30 s (`TvDrawer`).
- With the controls hidden, Up, Down, Left and Right do what they do in the live
  player; a held Left or Right scans, as in a film. The channel keys
  step the lineup after 300 ms. Opening Channels cancels a pending step. A
  selection that needs a live session returns to the guide to start it. A
  phone's Stop while this player closes ends that change, and so does any
  other screen that opens in its place: the guide then starts nothing.
  Before the first frame OK opens Channels too. A channel keeps the name it
  was chosen with when the lineup does not list it.
- Off in channel mode: Up Next and auto-play next, Skip Intro, Skip Recap,
  Skip Credits and the marker bands, the resume position, the track
  preference write, and subtitle search and download (a download adds a
  subtitle to the library's file, and watching a channel changes nothing in
  the library). The player has no version picker in any mode. The start
  names no title in its fence. Nothing writes library progress,
  continue-watching, watched state, or history; the session's own progress
  posts stay, as the server's heartbeat.
- `tv.last_channel` is written for this device 5 s after a play's first
  frame on the channel, not for a channel whose program never started, and
  not when it already holds that channel. A failed save waits another 5 s
  before retrying while the channel stays on air. Back in the guide, focus goes to
  it.
- The channel's position counts from the tune's answer by a `roTimespan`, so
  a step of the Roku's clock during a play moves neither it nor the seek
  limit.

**Roku differences.** What Roku cannot do, or does with keys Apple's remote lacks:

- **The keyboard.** tvOS has one line of letters across the top. Roku's own
  keyboard, which certification asks for (voice entry, the phone's keyboard), is
  a block. It stands at the left, as in Silo's Search, and what is found at its
  right. In a player's channel list it stands over the picture, which is shown
  small above it.
- **No swipes.** A moment is picked with Left and Right alone.
- **More keys.** `*` opens the menu too, and the captions in the live player.
  Rewind, Fast Forward, Replay, Play and a Roku TV's channel keys work at once,
  whatever has focus. Play opens a program's details on the page.
- **Captions** in the live player are Roku's, whose mode is the TV's own setting:
  the button opens Roku's modes instead of switching them on and off.
- **No blur or shadows.** Panels are nearly opaque, and nothing fades.
- **When it ends.** The scheduled player's time left says when its program ends
  ("−12:34 · Ends 9:30 PM"), in the guide's zone. Apple TV says it for a film too;
  Roku's film player does not yet.
- **Audio, Subtitles and Playback** in the scheduled player show their picture
  alone when a language's names don't fit the row.
- **A source that went to a higher rank** (`outranked`) says that the live
  stream limit was reached, as the server's document asks; Apple TV says that the
  channel stopped.
- The history in the player's filter leaves out what the filter hides, as on
  Apple TV, only while the list holds all of its channels: a long lineup is read
  in parts, and Roku doesn't know the rest.
- Home closes an app without telling it (AG-572), so a live session outlives
  it until the server has heard nothing for 45 s.
- "Next", and the program's start and end, come from the channel's own On Now item
  (`GET /tv/on-now?channel_id=`), which names the next program also inside a
  run of short ones, and whose `utc_offsets` cover those times; they show in
  the zone the guide uses. A read that fails is tried again after 20 s, as on
  Apple TV.
- A scheduled channel's session that the server ends after a long pause leaves the player for the
  guide with the paused-timeout notice, as for a title.
- Home station cards and external links open the guide and use its normal
  channel controls. The server supplies the channel mode under the active
  profile. A stale Home card cannot play a newly hidden station. An explicit
  link can still open an unlisted station when the server permits it, just
  like a remembered last channel. See section 10.1.

## 6. Application architecture

### 6.1 Proposed repository layout

```text
manifest
source/
  main.bs                  app entry point and launch arguments
  api/                     centralized /api/v2 requests, Problem Details, URLs
  auth/                    session, refresh, profile, and registry state
  playback/                v3 DTO mapping, capability probe, plan execution
  settings/                supported settings contract, options, and scoped writes
  storage/                 typed registry access
  util/                    bounded shared helpers
components/
  AppScene.xml/.bs         root state machine and navigation stack
  theme/                   design tokens from section 5
  screens/                 setup, sign-in, profiles, home, library, search, detail
  player/                  Video node wrapper and playback chrome
  tasks/                   network and decoding Task nodes
  views/                   reusable rows, cards, dialogs, empty/error states
images/                    packaged icons and splash artwork
locale/                    localized strings, generated by silo-translations
i18n-charsets/             each language's characters, for the CJK font subset
tests/                     Rooibos unit, contract, and device-flow tests
  fixtures/                vendored server fixtures with a SOURCE pin
docs/
  spec.md                  this specification
```

### 6.2 State and navigation

`AppScene` owns a small explicit state machine:

```text
server setup -> sign-in -> profile selection -> main shell -> detail -> player
      \-> server update required
```

Profile selection starts on Change Account when the session asks for the
account first (section 7.5).

The scene owns one navigation stack. Each stack entry records its route,
parameters, and focus restoration key. Back behavior follows section 5.3. No
screen may infer its previous screen from global flags. A screen's own
navigation acts only while that screen is on top: a change it asks for while
another screen covers it, such as an answer that arrives under the Companion
screen, waits until it is on top again and is dropped if it is released first.
A server check or password sign-in under way when another screen covers its
screen stops, so its answer cannot change the session under it. A code
already approved still signs the Roku in: its poll in flight answers, and
the first sign-in to finish keeps the session (section 7.2). While a check
or sign-in runs on screen, the remote's keys wait for it, Back included, as
tvOS disables its buttons.

### 6.3 Threading and ownership

- SceneGraph components own rendering and focus only.
- HTTP, JSON parsing of large responses, and other potentially blocking work
  run in `Task` nodes.
- A task publishes an immutable result envelope containing request ID, status,
  headers needed by the caller, decoded body, and normalized error.
- Screens ignore results whose request ID is no longer current. Navigating away
  therefore cancels ownership even if Roku cannot cancel the underlying HTTP
  operation immediately.
- One auth coordinator owns access-token refresh. Concurrent `401` responses
  join the same refresh operation, and each original request is retried at most
  once.
- The player owns the active playback attempt. No browse screen retains or
  mutates a `Video` node.

### 6.4 API client rules

- v2 errors are RFC 9457 Problem Details (`application/problem+json`). The
  client reads the problem identifier from the final path segment of `type`
  and never parses `detail` for control flow. The diagnostic overlay may show
  the request ID from `instance`.
- `401 invalid_token` (an expired or invalid access token) or
  `401 token_refresh_required` (the account's role changed) on an
  authenticated request: refresh once through the coordinator and retry the
  request once.
- Only a refused refresh signs the user out: `401 session_expired` (session
  revoked) or `401 invalid_token`.
- `503 dependency_unavailable` (with `Retry-After`) or
  `503 provider_unavailable`: keep the tokens, wait, and retry. A server
  outage never signs the user out.
- A refresh that fails without a refusal waits `Retry-After`, or 30 s, before
  the next. When it got no answer, or only a gateway's `502`, `503`, or `504`
  without `Retry-After`, the next answer from the configured origin (such as
  Retry's `system/info` or the `401` itself) ends that wait, so a `401` after
  an outage refreshes at once.
- `422 validation_failed` is a client bug. It is shown as a generic error and
  recorded in the diagnostic overlay without request bodies.
- Login, PIN verification, and device-login start are never replayed
  automatically after an uncertain response.
- Collections use cursor pagination: pass `page.next_cursor` back unchanged as
  `cursor`.
- Feature detection uses each domain's capability document. `server_version`
  and `contract_digest` are diagnostic only.

## 7. Server connection and authentication

### 7.1 Server origin

The client accepts only an `http` or `https` origin. It removes trailing
slashes and rejects URLs containing credentials. It checks the origin with the
unauthenticated `GET /api/v2/system/info` before presenting sign-in and
requires `api_major` 2. Any other answer, including a v1-only server, shows the
"server update required" screen.

Roku follows HTTP redirects without telling the app and re-sends a login body
on a `307`, so the same check also confirms where its request arrived. When
the answer carries `request_origin` (`scheme://host[:port]`, the origin the
server saw the request reach), it must equal the configured origin once both
are normalized (lowercase scheme and host, numeric port, default port
removed). An answer without it, from a server too old to report it, is
accepted with a warning (the exception below). Until the check passes in the
current app run, nothing that carries a credential is sent: sign-in, token refresh, PIN checks, sign-out, authenticated requests,
and media headers wait for the check and then fail if it refuses.

- The check runs at server setup and again at every launch for the stored
  server, a restored session included.
- A server without `request_origin`, too old to report it, is accepted in
  every build with a logged warning (decision of 2026-10-25; release builds
  used to refuse it).
- A different origin, or a value that is not an origin, is refused in every
  build: inline on the setup screen, and with the "server update required"
  screen for a stored server.
- A check that gets no answer refuses nothing for good; the next request that
  needs credentials checks again. Try again on the update screen checks a
  refused server again.
- This confirms the check's route only. Keeping authenticated `/api/v2` and
  media routes on that origin is the server's guarantee (S-20), verified by
  hardware test H1.

No Roku rule found so far addresses plain HTTP. Self-hosted installations
suggest allowing LAN HTTP. As in the existing apps, the client asks "Connect
without encryption?" before using plain HTTP (section 5.4), and it never
silently downgrades an HTTPS URL. Roku trusts only its system CA
bundle and certificates packaged with the app, so private-CA and self-signed
HTTPS servers are unsupported in the first release. The client will not ship a
bypass for certificate validation.

### 7.2 Account sign-in

Sign-in leads with on-device username and password whenever the server takes
passwords, and offers "Use your phone instead" as the alternative while
running the device-code loop in the background for companion phone pairing
(section 5.4). Sign-in first reads `GET /api/v2/system/setup`; a server that
still needs its first administrator (`needs_setup`) gets the "This server
isn't ready" screen (section 5.4) instead of the form. Any other answer,
including an older server's 404, goes on:

1. `GET /api/v2/auth/providers` and `GET /api/v2/auth/device/capability` run
   in parallel so the screen settles in one round trip and immediately reports
   a terminal code status to companion pairing when device sign-in is
   unavailable. When the server offers sign-in with a code (`state`
   "available"), the screen starts a device login (`POST /api/v2/auth/device/start`)
   and polls it (`/poll`) in the background (or in the foreground when password
   login is disabled): at once, then after each answer's `poll_after`, or the
   start's `interval` when an answer gives none, at least a second apart; an
   expired code is replaced in place for up to an hour, then the screen pauses
   until Show a new code; failures back off from the interval to 30 s, and a
   streak of 10 s (getting a code) or 30 s (polling) shows "Can't reach", 60 s
   of 429s "Too many sign-in attempts", while retrying goes on. The code goes
   on under the Companion screen, whose phone confirms this code
   ([`companion-pairing.md`](companion-pairing.md) section 5). A password
   sign-in stops the polling while it runs and withdraws the code when it
   succeeds; leaving the screen, Change server, or a new code withdraws the
   one before (`/cancel`). Back that closes the app from this screen withdraws
   the code too, and the app closes once the withdrawal answers or after 2
   seconds: Roku tells an app nothing as it closes. An approval installs the
   session as a password sign-in does. When `password_login` is false and
   there is no code, the server offers only browser sign-in, which Roku does
   not allow: the client explains that the server administrator must enable
   password sign-in, and stops there.
2. The username and password are entered with the Roku voice keyboard and
   posted to `POST /api/v2/auth/login`.
3. Access and refresh tokens are written to an app-specific registry section
   only after sign-in succeeds.
4. `GET /api/v2/account/me` validates a restored session.
5. `POST /api/v2/auth/refresh` rotates both tokens through the centralized
   single-flight coordinator.
6. Logout calls `POST /api/v2/auth/logout` when reachable and then clears all
   local credentials regardless of the network result.

Every sign-in sends `X-Silo-Device-Id`, `X-Silo-Device-Name`, and
`X-Silo-Device-Platform: roku`, so the session appears correctly in the
account's session list.

Roku certification criterion 2.2 requires on-device authentication and
prohibits off-device sign-in or activation, and Roku's rendezvous-linking
page says "Only TVE apps may use rendezvous linking". By the project
owner's decision of 2026-10-29, sign-in with a code (`/api/v2/auth/device/*`)
leads sign-in in every build anyway, so the Roku matches tvOS; the owner
accepts that this may fail criterion 2.2 at submission. Browser-based OAuth
sign-in stays excluded. Profile handoff reuses the device login for a
temporary session; it is on in every build by the project owner's decision
of 2026-10-25, before Roku confirms it
([`silocontrol.md`](silocontrol.md) section 2.3). Companion sign-in, where
a phone on the network signs a new Roku in with a device login it
approves, ships in every build too
([`companion-pairing.md`](companion-pairing.md) section 1). When a password
sign-in, the code on screen, and a companion approval overlap, the first to
finish keeps the session: the others' tokens are dropped, and open device
logins are withdrawn.

Saved servers and accounts (section 7.5): changing the server keeps the
one left behind, and its active account with its tokens, profile tokens,
and remembered profile. Switching back restores that account after
`system/info` confirms the origin again, with no new login. Credentials
go only to the active account's server with screens' requests; a saved
account's are sent only to end its session or list its profiles, and only
to an origin `system/info` confirmed in this run. Removing a saved server
signs out of every account on it; each session ends on its server only
when this run confirmed that origin, otherwise its tokens are just
forgotten here.

An app update must not force the viewer to sign in again (criterion 4.1).
Registry layout changes migrate stored sessions instead of discarding them.

The Roku registry is treated as app-scoped persistence, not as a general secret
manager. Tokens must never appear in logs, error dialogs, crash breadcrumbs,
analytics, or copied diagnostic payloads.

### 7.3 Profiles

After sign-in the client loads `GET /api/v2/profiles`. Under Profile
Selection's Automatic, launches reopen the last profile chosen on this
device (section 5.4), after checking that it still exists and remains
permitted; Every Time and the timed choices show the picker instead, or
Change Account when several accounts are saved (section 7.5), as
section 5.4 says, and forget the device's profile tokens first. Profile
Selection, the offer, and the time of last use are kept in the registry on
this device only, across sign-outs, and are never sent to the server, as
on tvOS and Android TV. The client never picks a profile
the viewer has not chosen on this device, so it never falls back to a child
profile on its own. The one exception is a deep link with no profile open,
which may use the account's first non-child profile (section 10.1).

PIN-locked profiles use `POST /api/v2/profiles/{id}/verify-pin`. A wrong PIN
answers `200` with `valid: false`. Five wrong PINs lock the profile for five
minutes, and the server answers `429` with `Retry-After`. The client shows
the remaining time, as the server's auth guide recommends ("Too many
incorrect PINs. Try again in 5 minutes."), and never retries a PIN check on
its own. The issued profile token is bound to the current login session; the
client stores it with the remembered profile and asks for the PIN again only
when the server refuses it.

When the server refuses the open profile's token (`403
profile_verification_required`, for example after the PIN changed):

- the client forgets that token alone, keeps the remembered profile, and
  answers the refused request as it is, without replaying it;
- no profile counts as open, so the app returns to profile selection, which
  reopens that profile and asks for its PIN; opening it again always needs a
  new PIN;
- its playback is closed, and the session's stop waits for the new PIN's
  token; it is never sent with another profile's credentials.

Creating a profile takes the household's primary profile, which the
picker has not chosen (Add profile, section 5.4; from the avatar menu's Add
Profile, section 5.3, it is the open profile, the account's only one, and
is asked for its PIN again all the same). As tvOS and Android TV do,
the client acts as it without opening it: for a PIN-locked primary, the PIN
screen sends `verify-pin` once, and the token stays in the account session's
memory, never in the registry. `POST /api/v2/profiles` then carries the
primary's `X-Profile-Id` and that token. The session forgets it when New
Profile closes, when the server refuses it (`403
profile_verification_required`; the request is not replayed), or when the
session ends; the remembered profile and the open one are untouched, and
opening the primary to watch still needs its PIN. The create is never
retried (`non_retryable`): a request without an answer may have created the
profile, so the picker reads the list again instead.

### 7.4 Request headers

Every authenticated request carries:

- `Authorization: Bearer <access token>`;
- `X-Profile-Id: <active profile>` once a profile is selected;
- `X-Profile-Token: <verified PIN token>` when the profile requires one;
- `X-Silo-Device-Id: <random per-install ID>`, made only of letters, digits,
  `.`, `_`, `:`, and `-`, at most 128 characters;
- `X-Silo-Device-Name` and `X-Silo-Device-Platform: roku`;
- `X-Silo-Client: Silo Roku`, `X-Silo-Client-Version`, `X-Silo-Client-Build`,
  and `X-Silo-Client-Channel` (`release`, `beta`, `sideload`, or `dev`);
- `Accept-Language: <applied language>` (`en`, `es`, `de`, `fr`, `pt-BR`,
  `nl`, `ja`, `zh-Hans`, `it`, `ru`, `pl`, `tr`, `sv`, `hr`, `cs`, `uk`,
  `da`, `nb`, `fi`), only to the configured server, like the client headers.

Settings reads and writes also send `X-Silo-Client-Family: tv`.

The installation ID is generated once and stored in the registry. A Roku
hardware serial number or advertising ID is not used as Silo's device identity.
SiloControl discovery, cast links and hello always use the installation ID.
Authenticated requests for a paired account use its paired device ID.

### 7.5 Several accounts per server

Silo keeps more than one account per server, as the Apple and Android apps
do (multi-account design spec of 2026-11-02, written for Apple and Android
and applied here to Roku).

**Storage.** Registry layout 2. `silo` holds the device's values (origin of
the active server, installation ID, pairing key, Profile Selection, last
use) and `active`, the active account's `localAccountId`. `silo.accounts`
(21 KB) holds the saved servers as one JSON list (`servers`: origin, name,
the viewer's label, last use) and one JSON entry per account under
`a.<localAccountId>`: server, the server's user ID, username, tokens,
remembered profile, PIN proofs, the last profile list (for the picker)
with the profile limit that list gave (for the avatar menu, section 5.3),
when it was added and last used. `localAccountId` is a UUID made on this
device and every local key uses it; the server's user ID only finds a saved
account again when the same person signs in, which refreshes that account
instead of adding another and ends the session it replaces on the server.
Past the budget, the least recently used accounts lose their profile lists,
then their sessions (they stay, needing to sign in again), then go. At most
eight servers and twelve accounts are kept.

With a saved pairing or Sync inbox, the writer preserves all saved sessions,
paired profiles and queued work. Before rotating credentials, Roku checks
that two replacement tokens of 4,096 bytes each would fit. If space is
tight, it keeps the existing refresh token valid by deferring the request.
A viewer may need to remove an unused account before refreshing can resume.
Until the refresh settles, changes to the account or server must leave
that space available. After rotation, changes must still fit alongside
the actual tokens so a failed registry flush can retry the save.
A larger profile list can still inform the current
session while the saved picker keeps its previous list.

**Approval recovery.** Before applying a device or companion login, the
writer records the old values of changed keys and the names of added keys
in `silo.accounts.approval_undo`. It refuses the login before changing rows
if the temporary record would exceed the accounts budget. On restart the
reader applies this record before decoding the viewer. The writer flushes
the rows with the record in place, then removes it and flushes again.
If the final flush fails and the record cannot be restored, the result
stays pending until the previous account has been saved again. If that
save also fails, Roku can automatically persist the staged account without
the undo record. A restart during this interval can open the incoming
viewer even though the phone received no confirmation. The registry then
looks the same as a completed approval. A pending approval does not
guarantee that the previous viewer will return after a restart.

**Downgrades.** Approval commits the viewer in `silo.accounts.selected`.
The device section mirrors the selection and retries a failed save. An
older build that reads only `silo.active` can reopen the previous viewer
until that retry succeeds. Even after the mirror catches up, a build
that rewrites the accounts section without pairing and Sync support
can discard pairing data and the inbox, including queued logouts. A
subsequent upgrade cannot reconstruct those values. Use a build that
understands both the selection and these fields when reverting.

**Migration.** Main moves layout 1 (one session per server, in `silo` and
`silo.servers`) to layout 2 before the scene starts, with no network: each
server with a saved account becomes an account with a new `localAccountId`,
keeping its tokens, the server's user ID (layout 1 stored it), remembered
profile, and PIN proofs; the recent Watch Party is moved to the new ID. The
layout-1 keys are deleted only after layout 2 reads back; until then the
next launch migrates again. Only the migration reads layout 1. Browse's
sort and filters are keyed by a digest that cannot be re-keyed, so a
migrated account keeps the keys it had (no account part); an account
added later keys them with its ID, and its sign-out deletes them.

**Picker and Change Account.** "Who's watching?" shows the open
account's profiles, as before, from the account's last profile list when
the server cannot be reached. Change Account, in the picker's footer (in
Change server's place) and in the avatar menu (in Switch Server's), shows
a rail of the saved servers, each with its mark (its branding's
`mark_url`, else the Silo project icon) and name, the active server first,
then by last use, with Add server under them; beside it, the selected
server's accounts, each with its profile count, the open one badged
Current and one that needs to sign in again badged "Sign in again", then
Add an account on that server. Left and Right move between the rail and the
accounts; an arrow shows when either has more rows to scroll. OK on an
account makes it active, on its server, and shows its picker; on one that
needs to sign in again, sign-in with its username filled in, where Back
returns to Change Account. With no account open (after a sign-out or an
expiry) while another has a session, Change Account is the root screen
instead of the picker. Add, after the profiles, opens a sheet of three
choices: Add a profile (when the household has a primary profile, as
before), Add an account (Change Account, on the active server's Add an
account), and Add a server. After a sign-in, an account with one profile
and no PIN opens; otherwise its picker shows. Under Profile Selection,
Automatic restores the last account and profile, and a single profile
without a PIN never shows the picker.

**Change Account in the picker's place.** When Profile Selection asks who's
watching, at a launch under Every Time or after a timed choice ran out, and
when Silo comes back from a sleep that asks (section 5.4), a Roku with two
or more saved accounts shows Change Account as the root screen where the
picker would have shown or the only profile would have opened. Saved
accounts are counted across every saved server, those that must sign in
again included. No profile is open while it shows. It opens as it does
elsewhere: the account used last is badged Current, its server is selected,
and its card has focus. OK on an account, Current included, opens it as any
choice on Change Account does: its only profile without a PIN opens
directly; otherwise its picker shows and waits for a choice; an account
that must sign in again goes to sign-in with its username filled in (one
whose password must change says so on its picker, as before). Back leaves
the app from the accounts or the servers, as it does on the launch picker;
there is nothing to return to. With one saved account nothing changes, and
neither does Automatic. A sign-in, a saved server chosen from the list, and
Switch Profile go to the account's picker as before, and a deep link still
opens a profile without a screen (section 10.1). The first profile opened
on a new TV is offered as "Open {name} automatically?" as before.

**Signing out.** The avatar menu's Switch Server is now Change Account. Its
header adds the username after the server while the active server has more
than one saved account. Sign Out asks "Sign out of {account} on {server}?"
and signs out of the active account only: its session ends on the server
(best effort), and its tokens, profile list, PIN proofs, Browse sort and
filters, and recent Watch Party go. A saved server never stays without an
account (owner decision, 2026-11-03): signing out of a server's last
account removes the server too, and the confirmation adds "{server} will
be removed from this Roku."; there is no separate Sign Out & Remove Server.
Then, with another account's session to go to, Change Account shows,
otherwise sign-in (on the most recently used saved server when the server
went), or server setup when no server is left. At launch, saved servers
with no account go (servers kept after a sign-out before accounts), except
the active one, and none when an account entry cannot be read. Back from
signing in to a server with no account yet removes it. A refused refresh
is not a sign-out: the account stays, its server with it, and with another
session to go to Change Account shows it with "Sign in again".

**Settings › Accounts** replaces the Server category: for each server, its
accounts with their profile counts (OK signs out, or offers Sign In Again
for an account that needs it), Add an account on {server}, Rename Server
(the viewer's label, which wins over the server's own name), and Remove
Server, which signs out of every account on it; then Add a server.

Roku-specific deviations from that design: by the project owner's
decision of 2026-11-02, the picker shows one account at a time with a
Change Account screen (servers on a rail, each server's accounts beside
it), rather than the design's single picker merging every account's
tiles, and Add an account reaches every saved server, not only the active
one; a server without a mark of its own shows the Silo project icon where
the design shows its initial; the Android and Apple apps follow the
design. There are no
downloads and no push notifications on Roku, so nothing about them
applies. Signing in as a different account on an expired one keeps the
expired account saved rather than replacing it (no downloads to lose). A
migrated account's Browse entries are not deleted at its sign-out and age
out of Browse's budget instead.

## 8. Catalog and browse behavior

### 8.1 Endpoints

The first release consumes:

- `GET /api/v2/user/libraries` to decide which library tabs exist;
- `GET /api/v2/home/capabilities` for `include_items_max`,
  `row_item_limit_max`, and `section_item_limit_max` (section 5.5).
- `GET /api/v2/home/layout` and `GET /api/v2/home/sections/{id}/items` for
  Home (`row_item_limit_max`).
- `GET /api/v2/home/sections` for Home fallback (`section_item_limit_max`) and
  unchanged without `item_limit` for On Deck and Watch Party.
  `collection_posters` uses `collections`.
- `GET /api/v2/library/{id}/sections` (`section_item_limit_max`) and
  `GET /api/v2/library/{id}/sections/{section_id}/items` (no `item_limit`) for
  library Recommended rows.
- `GET /api/v2/catalog?source=section&section_id={id}&scope=home`, or
  `scope=library&library_id={id}`, 40 cards a page with cursor pagination
  and the poster width, for a row's page;
- `GET /api/v2/library/{id}/collections` for the library's collection index;
- `GET /api/v2/catalog?source=library_collection&collection_id={id}` or
  `source=user_collection` for collection titles, with `limit=40`, cursor
  pagination, and supported artwork widths. Only explicitly typed mixed-library
  views add `library_id` and `type=movie|series`; ordinary and untyped views
  preserve collection membership across libraries;
- `GET /api/v2/catalog` for paginated browse, with `type`, `sort`,
  `name_prefix` for the alphabet rail, and `match` and `groups` for the
  filters, and with `limit=1&skip_total=true` for whether a filtered
  library that shows nothing is empty;
- `GET /api/v2/catalog/filters?library_id={id}` for a library's filter
  values;
- `GET /api/v2/catalog` with `q` for search, using `type=video_with_episodes`
  when `GET /api/v2/catalog/search/capabilities` advertises it, and `video`
  otherwise;
- `GET /api/v2/catalog/items/{id}` for detail, with `library_id` when the
  title was opened from a library page's rows or grid (that library) or
  from a Home row whose section carries `library_id` (a row filtered to one
  library, silo-server #5758), so the server's
  `catalog.scope_versions_to_library` setting applies; its season and
  episode reads send the same `library_id`. `getWatchState` is never
  narrowed, so the page's Edition and Version menus, and Auto, offer only
  the watch state's files that the item read (a movie) or the episode list
  (an episode) listed. An empty list offers no versions. A nonempty list
  with no playable match falls back to every file
  (`catalog.selection.scoped`), as the web offers its scoped item read's
  versions. The player reads the watch state again for itself, so its own
  menus, Up Next, and a Play pressed before the page's read arrives
  (`playback.intent.chooseVersion`) still choose from every file. Titles
  opened through Explore all keep the library of the library page or the
  filter of a Home section. Collection rows and collection pages omit it.
- `GET /api/v2/catalog/box-sets?q=`, `GET /api/v2/catalog/box-sets/{id}?library_id=`,
  and `GET /api/v2/catalog/items/{id}/box-set` for movie box sets in
  Search, the box set page, and a movie page's row, when the search
  capability advertises `box_sets` (section 5.6);
- `GET /api/v2/recommendations/similar/{item_id}?limit=12` for detail
  recommendations;
- `GET /api/v2/catalog/people/{id}` for the person page's header;
- `GET /api/v2/catalog?source=person&person_id={id}&type={video|movie|series}&sort=-year`,
  40 cards a page with cursor pagination and the poster width, for the
  person page's titles, and the same with `limit=1` and `type=movie` or
  `series` for whether its Movies and Series pills show;
- `GET /api/v2/catalog/series/{id}/seasons` and
  `GET /api/v2/catalog/series/{id}/seasons/{num}/episodes`;
- `GET /api/v2/watch/{id}` for the playable projection, including
  `marker_segments` and each version's `chapters`;
- `GET /api/v2/audio-prefs/{key}`, and `PUT` and `DELETE` on it and on
  `/api/v2/subtitle-prefs/{key}`, for the audio and subtitle tracks the
  profile chose on a detail page (section 8.5);
- `GET /api/v2/settings/values/effective` for the profile's preferences;
- `GET /api/v2/settings/contract/capabilities` for whether the server
  serves the episode spoiler settings (section 5.6), and in Settings for
  whether it saves several settings in one write (section 5.8.1);
- `PUT /api/v2/settings/values/batch` for a subtitle language and Always on
  together (section 5.8.1);
- `GET /api/v2/theme/branding` for server branding;
- `GET /api/v2/capabilities/personal-lists` for whether Watchlist and
  Favorites show;
- `GET /api/v2/watchlist`, `/api/v2/favorites`, and `/api/v2/history`, 40
  cards a page with cursor pagination and the artwork widths, for the list
  pages; `PUT` and `DELETE` on `/api/v2/watchlist/{id}` and
  `/api/v2/favorites/{id}`; `POST /api/v2/history/remove` with one target;
- `POST` and `DELETE /api/v2/watched/{id}` to mark a movie, episode,
  season, or series watched or unwatched;
- `GET /api/v2/shuffles/capabilities` for whether and what Shuffle is
  offered; `POST /api/v2/shuffles` to start one (scope `library`,
  `series`, `season`, `library_collection`, or `user_collection`); `GET`, `DELETE`, and
  `POST .../advance` and `.../skip` on `/api/v2/shuffles/{id}` in the
  player (section 5.7);
- `GET /api/v2/recommendations/discover` for the For You tab's rows, and
  `GET /api/v2/calendar` for the Calendar tab's week (section 5.10);
- `GET /api/v2/profiles/avatar-catalog` for the localized farm pictures,
  `POST /api/v2/profiles` to create a profile as the household's primary
  profile, and `GET /api/v2/user/libraries` without profile headers for the
  libraries a child profile may be given (sections 5.4 and 7.3);
- `GET /api/v2/catalog/themes/capabilities` for whether theme music plays,
  and `POST /api/v2/catalog/items/{id}/themes/{theme_id}/playback` for a
  theme's grant, whose URL the Audio node plays (section 5.6);
- for Requests (section 5.11): `GET /api/v2/requests/status`;
  `GET /api/v2/requests/discover`, `.../discover/rows/{row_id}?page=`,
  `.../discover/{studios|networks|genres}`, and
  `.../discover/browse/{studio|network|genre}/{slug}?page=` (a genre with
  `media_type=movie`); `GET /api/v2/requests/search?q=&media_type=all&page=`;
  `GET /api/v2/requests/detail/{media_type}/{tmdb_id}`;
  `GET /api/v2/requests/mine` (`limit` up to 50, cursor) and
  `GET /api/v2/requests/{id}`; `POST /api/v2/requests`;
  `POST /api/v2/requests/{id}/cancel`; and `PUT` and `DELETE
  /api/v2/requests/follows/{media_type}/{tmdb_id}`;
- `GET /api/v2/subtitles/providers/status` for whether Search Subtitles…
  shows, `POST /api/v2/subtitles/search` for one language of the playing
  file, and `POST /api/v2/subtitles/download` for the result chosen,
  sent once (section 5.7);
- `GET /api/v2/capabilities/metadata-ai` for whether and how descriptions
  translate, and `POST /api/v2/catalog/items/{id}/translate-description`
  to translate an item's, a season's, or an episode's descriptions into
  the language its read reported missing (sections 5.5 and 5.6).

### 8.2 Loading rules

The client never loads an entire large library to sort or filter locally.
Pagination, access filtering, section composition, and search stay server-side.
Rows retain a bounded window around visible content, and image requests use
server-provided image resources sized for their presentation.

Every primary surface defines loading, empty, recoverable error, authorization
error, and stale-session states, presented as section 5.8 describes. A failed
row does not blank the entire home screen; it is left out while the other
rows remain usable.

### 8.3 Series play target

A series or season detail whose `play_content_id` names an episode also carries
`play_season_number`. The detail screen opens on that season, and the primary
action plays that episode. Deep links to a series use the same target
(section 10).

### 8.4 Images

Artwork comes from the image URLs in server responses, sized for the card that
shows it. Images are dropped from memory when their row leaves the retention
window and on any account, profile, or server change.

### 8.5 Server-stored preferences

The client reads the active profile's effective settings and applies the
playback keys the existing TV apps honor:

| Setting key | Roku behavior |
| --- | --- |
| `player.video_skip_back_seconds`, `player.video_skip_forward_seconds` | Left/Right and Replay skip step |
| `playback.audio_language` | Before settings manifest revision 35, No preference and Original language (`x-silo-original`) are distinct. From revision 35, Original language writes null. Stored `x-silo-original` and legacy `original` select that same row. Use Profile Setting removes the device override. Under Auto, a server with per-codec channel ceilings chooses the track. Otherwise Roku uses the version's `effective_audio_track_index`, then the preferred language's best mix (section 9.7). With no matching language or an original language preference, the watch projection lacks the item's original language, so Roku ranks playable defaults, playable mixes, defaults, then other mixes without favoring English. An explicit detail pick sends `audio_track_index` because the watch projection provides no track ID. |
| `playback.subtitle_mode`, `playback.subtitle_language`, `playback.show_forced_subtitles` | The client picks the initial subtitle track from the first plan's subtitle inventory (section 9.7). When the title has no track in the subtitle language and forced subtitles are shown, that is the forced track in the audio's language, or none; never a forced track in an unrelated language. Without a subtitle language, or with None chosen for the library or series, Auto and Always on, like Off, show only that forced track, or none. A track chosen by hand still wins. One with neither a language nor a title, or with only a file name or a number for one, is found by its source, format, and flags, in the order of `playback.options.untaggedRank` |
| `playback.subtitle_fallback_language` | The language Auto and Always on use when the preferred subtitle language has no track the Roku can show, or only forced ones while the fallback language has a full track (SDH counts as full). In Auto, audio already in the fallback language never uses it: with no track in the preferred language it gets no full subtitles, and one that has only forced tracks keeps them. It does nothing with subtitles Off or without a preferred language, and a remembered track still wins over both. With a fallback set, no full track in the preferred language, and in Auto audio in another language than that, only the very track remembered comes before the fallback: the same source, language, format, flags, and any label it had. For a track with neither a language nor a real title, that is one `untaggedRank` gives 3 or more, so another episode's file name or number counts. A similar one plays, as without a fallback, when the fallback has no track to use. A track the server refused for the file this session counts as missing. Playback and the detail page both read it only as the watch projection's `effective_subtitle_fallback_language`, which applies series and library values, so they name the same track |
| `playback.preferred_quality`, `playback.max_bitrate_kbps` | `quality_preference` and `bandwidth_cap_kbps` sent with start; the cap goes with every later start and replan too, and a quality chosen in the Playback menu replaces the preference for that title |
| `playback.intro_skip_mode` | Skip button versus automatic skip (`playback.auto_skip_intro` is deprecated) |
| `playback.auto_skip_recap` | Recaps skip automatically instead of offering Skip Recap (section 5.7) |
| `playback.auto_skip_credits` | Credits skip automatically instead of offering Skip Credits (section 5.7) |
| `ui.title_art` | Off shows the text title instead of the title logo on Home and detail heroes (sections 5.5 and 5.6); the top bar's shell reads it when Home or a library page starts, and the detail page uses that read |
| `playback.auto_play_next` | Up Next countdown and autoplay; the player's toggle (Up Next's and the Playback menu's) writes it for this device (`profile_device`), as tvOS does |
| `playback.next_up_enabled` | Whether Up Next appears near or at the end of a regular episode (manifest revision 33; read separately so older servers do not fail the main batch); when false, playback closes cleanly at completion without opening Up Next or auto-advancing, while shuffle keeps its own queue. Combined with `playback.auto_play_next` into Settings › Playback › Next episode (`Auto-play \| Ask \| Off`) |
| `playback.next_up_prompt_seconds` | How long before the end Up Next opens, and what its countdown counts from (0 to 120 s; 0 opens it only at the end; applies while `playback.next_up_enabled` is true) |
| `tv.live_buffer_seconds` | Only shown and written in Settings (section 5.8.1); the server applies it when a live session starts. Read on its own, so a server without the key does not fail the other rows |
| `tv.on_screen_logos` | Whether the player draws a scheduled channel's logo over its picture (section 5.12); read on its own by the player with each read of a channel that has a logo, and by Settings with the live buffer. Nothing is drawn while it is off or was never read |
| `catalog.hide_unwatched_episode_images`, `catalog.hide_unwatched_episode_overviews` | Blur an unwatched episode's still and hide its description (section 5.6); read on their own when a page with the top bar starts, where the settings contract serves them (revision 17), and written by Settings under Appearance for the profile (`profile`, the only scope the manifest allows) |
| `ui.theme_music_enabled`, `ui.theme_music_loop` | Whether detail pages play their theme music, and whether it repeats (section 5.6); combined into Settings › Appearance › Theme music (`Off \| Once \| Loop`), writing both keys in order for `Once` and `Loop` at `profile_device` |
| `catalog.metadata_language` | The language the server returns titles, descriptions, and artwork in (sections 5.5 and 5.6); Settings reads it for General › Metadata Language and writes it for the profile (section 5.8.1) |

Profile Selection (section 5.4) is not a server setting: as on tvOS and
Android TV, it is this device's alone and lives in the registry.

Start has no language member, so language preferences are applied by choosing
tracks, as Android TV does. Settings marked `client_local` in the server's
settings manifest, such as `player.resume_rewind_seconds`, are not served by
the effective-settings endpoint; the client uses their manifest defaults.
Subtitle appearance is left to Roku's system caption settings (section 9.7).
Settings writes supported preferences through `PUT /api/v2/settings/values/{key}`
with a typed `{ "value": ... }` body and an explicit `scope` query. Playback
controls (other than video skip intervals and Channel logos on screen, which
write at `profile` scope) and theme music use `profile_device`,
with overridden Playback rows marked `Custom` and cleared as a group by Reset
playback for this device (sending `DELETE` at `profile_device` for Playback
keys only). App language writes at `profile` scope after clearing any stale
`profile_device` override; the four subtitle track controls write at `profile`
scope first and clear any stale `profile_device` override only after the
profile write succeeds (leaving series and library exceptions intact). Always
on with a language chosen for it (section 5.8.1) is the exception: one
`PUT /api/v2/settings/values/batch` holds both `profile` writes and the
`profile_device` clears, each entry with its own scope. Title
art, video skip intervals, the
spoiler settings, and metadata language use `profile`, as required by their
resolution order or allowed scopes. The fixed bottom caption bar shows concise
help for the focused row. It reads the server contract first and offers
only supported remote definitions; after each write it rereads effective
values, showing policy constraints rather than treating the write receipt as
the applied value. Failed reads disable editing; failed writes retain the
previous display and offer retry (and partial multi-key writes reread effective
values while preserving the error notice). Requests use the central API
coordinator, with ordered, identity-fenced writes.

The client also writes the audio and subtitle picks below, as tvOS saves them
(decision D2, AG-222).

A detail page's Audio and Subtitles choices (section 5.6) are
remembered as tvOS remembers them (silo-apple `b90a86ea`,
`TrackSelectionPersistence`), in the server's per-series track preferences
rather than settings: the key is the episode's series, else the movie
itself, as on tvOS and the web. Choosing a track sends `PUT
/api/v2/audio-prefs/{key}` with its ordinal, language, and signature (its
language, title, embedded title, codec, layout, channel count, and default
flag), or `PUT /api/v2/subtitle-prefs/{key}` with mode `always`, the
version's own index for the track (not the combined ordinal a start
names), an external track's file name, and its signature (source,
language, codec, label, forced, hearing impaired); subtitles Off sends mode
`off` and index -1; Auto sends `DELETE`, so the profile's own preferences
apply again. A pick that changes nothing (OK on the value already chosen)
sends nothing. Writes for one kind and key go one at a time, in the order
picked, whichever page sent them and whether or not it is still open (the
API router's `orderKey` lines, as tvOS's `WriteOrder`); a newer pick
replaces one still waiting, and each goes only with the account and
profile it was picked under. The server has no conditional write, so this
order is what makes the latest pick the one it keeps (assumption AG-286).
A failure is logged and not retried: it costs the remembered track, never
playback. The server folds a remembered subtitle into the watch
projection's `effective_subtitle_track_signature`, which the page starts
on; a remembered audio track is read from `GET /api/v2/audio-prefs/{key}`
once per page (a 404 means none), behind the writes to that key still on
their way, and matched as the server matches it: the same signature, else
the same ordinal still in its language, else the best track in its
language. An audio pick made before that read answers cancels it, so the
pick, not the older answer, carries to the series' later episodes
(assumption AG-287). The version is not
remembered beyond the page, as on tvOS; the server's `last_file_id` makes
the version played Auto's next time.

A track the viewer picks in the player (Options, a phone's Options
choice, or a track Roku's `*` overlay changes to, section 9.7) is
remembered the same way, with the same bodies and key, as tvOS's and
Android TV's players remember theirs, so the series' next episode and the
next start of the title play it (`playback.trackPrefs`). The player sends
the write only once a plan plays the pick, as Android TV holds its writes
until the server commits the switch: a `track_change` the server refuses,
or answers with another track, is not remembered, and neither is any track
the player chose by itself (the preferences' subtitle after the first plan,
a caption-mode follow, a recovery). A subtitle downloaded during playback,
which the version does not list, is not remembered. Writes go under
Detail's owner, in the same lines, so a write outlives the player; a phone's
borrowed profile keeps them under the player's owner, fenced to that
profile. The page the player leaves to then starts its Audio and Subtitles
choices again from what the server remembers, keeping the version.

## 9. Playback protocol v3 over `/api/v2`

The normative contracts are in the Silo server repository:
[playback protocol v3](https://github.com/Silo-Server/silo-server/blob/main/docs/architecture/playback-protocol-v3.md)
and the [v2 playback API](https://github.com/Silo-Server/silo-server/blob/main/docs/playback-api.md).
This section defines only the Roku execution mapping.

### 9.1 Capabilities and installation

Before the first playback attempt, the client reads
`GET /api/v2/playback/capabilities` (with `If-None-Match`). It requires
`state: "available"`, `allowed: true`, `protocol_versions` containing 3, and
`features` containing `sequenced_progress_v1`, and it stores
`installation_id`. Every playback
mutation carries that `installation_id`. A `409 installation_changed` means the
server was replaced or restored: the client re-reads capabilities and starts a
new attempt.

### 9.2 Device capability probe

Before the first playback attempt, and again when Roku reports a relevant codec
or output change, the client builds a conservative device context from
`roDeviceInfo`:

- video codecs are included only after `CanDecodeVideo()` succeeds for the
  relevant profile/level/resolution combination;
- audio formats are included only after `CanDecodeAudio()` confirms the path;
- HDR is advertised only when both decoder and connected display evidence
  agree;
- AAC stereo is the baseline audio path;
- passthrough claims are initially empty until receiver-change behavior is
  proven;
- the supported resolution is the lesser of decode and current-output limits;
- `original_http` and `hls` are advertised independently. `progressive` is
  advertised as disabled, as the Android TV client does
  (`disabled_pending_seekable_transport`), until a seekable progressive
  transport exists;
- unsupported subtitle features remain false rather than being inferred from a
  related Roku capability.

Every build claims what the probe finds, on every device class; there are
no per-build or per-cohort switches (decision D-7 of
2026-10-25 in `implementation-assumptions.md`):

- video: H.264 and HEVC at the measured levels, and VP9 (profiles 0 and 2)
  and AV1 where `CanDecodeVideo` passes them. `CanDecodeVideo` takes no
  size or frame rate, Roku documents no VP9 level, and no recorded probe
  shows an AV1 level answered, so both take the largest H.264 or HEVC shape
  the ladder proved, and neither is claimed when the ladder proved none.
  That bound, and AV1's 8 and 10 bits from a bare `av1` answer (AV1's Main
  profile covers both), are inferred rather than probed. HEVC levels above
  5.1 are recorded but never counted;
- audio: AAC and MP3, AC-3 and E-AC-3 when every container passes, FLAC,
  and `pcm_s16le` and `pcm_s24le` when their probes pass (one `pcm`
  answer covers both: `CanDecodeAudio` takes no bit depth). A positive
  Opus probe establishes no surround support. Roku advertises Opus only
  with `codec_channel_ceilings_v1`, limiting it to two channels on
  `original_http` because a 7.1 track can play silently (#163). Roku documents
  Opus for MKV and WebM, not MP4, and stereo Opus in an MP4 plays silently
  (#199). `original_http` has one audio codec list for all its containers, so
  a start or replan claims Opus only when every file the plan may play is MKV
  (the server's container name for WebM too) or a file whose audio codecs are
  all known and none is Opus. Those files are the version the viewer chose, or
  under Auto every version the watch projection lists, because the server may
  fall back to another. Under Auto, Opus in an MKV is therefore converted when
  another listed version is an MP4 with Opus. DTS is not
  claimed until the server matches DTS variants (implementation plan S-8),
  because it would send a DTS-HD MA or DTS:X source as `dts`; DTS 5.1
  passthrough is still probed and names the output context. TrueHD, MLP, and
  DTS-HD are never claimed;
- output: HDR10 and HLG where the display reports them, HDR10+ beside HDR10
  where the display reports it, under the HDR output rule (an HEVC Main 10
  decoder, a 2160-line output, and an exact display answer);
- Dolby Vision P5 on the output and on `original_http` where the Roku is
  shown to output it, at the Dolby Vision level the HEVC Main 10 shape allows
  (9 at 2160p60, 7 at 2160p30, 5 at 1080p60). Roku has no Dolby Vision
  decoder probe, so that level is inferred from the HEVC ladder. P8 is never
  claimed: a P8.1 TS remux showed a green picture on the Ultra, and Roku
  documents only `dvhe.05` for HEVC Dolby Vision, so a P8 source plays its
  base layer (below). A Roku TV's panel does
  the Dolby Vision processing, so `GetVideoMode()` never shows it (run 11 read
  `2160p60` throughout) and the display's Dolby Vision flag is the evidence. A
  player shows it in its mode string: the Ultra 4850X reads `2160p60dv`
  outside playback too, and a player without Dolby Vision output never does;
- HLS explicitly advertises no Dolby Vision profiles while retaining the
  output's HDR10, HDR10+, and HLG support. A Dolby Vision P8.1 TS remux
  produced a green picture on the Ultra; the server chooses the supported
  HDR10 base-layer or tone-mapped fallback rather than sending native DV
  through that route. Direct originals keep P5;
- on an HDR10 output, with or without Dolby Vision, `original_http` sends
  `client_dv8_base_layer_fallback_v1` with `dv8_base_layer_compatibility_ids:
  [1]`, so a P8.1 original plays as its HDR10 base layer, and only when the
  capabilities document's `features` lists
  `dv8_base_layer_compatibility_ids_v1`: a server without it rejects the list
  as an unknown member, and the claim alone would also admit ID 2 (SDR) and
  ID 4 (HLG) sources, neither tested.

Hardware run 30 played one example of each claim the Ultra makes, not every
format and bound: Dolby Vision P8.1 as a TS copy remux decoded, but its colour
was not independently confirmed; a later P8.1 TS remux showed a green picture.
P5 as an MKV original engaged Dolby Vision with correct colours, confirmed
on the TV. Other exercised formats were
HDR10 and E-AC-3 5.1 as a copy remux, HLG, AV1 at 2160p50, and VP9 profile 0
at 2160p24 and profile 2 HDR10 as originals, and Opus, FLAC, and 16-bit PCM
decoded. 24-bit PCM, VP9 and AV1 at 60 fps, and HDR10+ were not exercised.
Dolby Vision on AV1 (profile 10) is not claimed.

### 9.3 Start and plan execution

1. Send `POST /api/v2/playback/start`: the v3 start request plus
   `installation_id`. Required members include `protocol_version: 3`,
   `client_features`, `file_id`, the active `profile_id`, a fresh
   `playback_attempt_id`, `quality_preference`,
   `subtitle_fidelity_preference`, `metered`, `client_capabilities`, and
   `client_playback_context`. `file_id` is the file the detail page
   shows: the version its Version menu chose, else Auto's file of its
   edition (section 5.6); a start without the page plays the start path's
   (the version last played, else the server's default variant, else the
   first). A version the viewer chose also sends
   `allow_alternate_versions: false`, as tvOS's pinned version does, so a
   buffering search keeps it, and Auto omits the member, so the server's
   fallback stays in the file's edition. A TV channel picks its version for
   the slot and omits the member too (section 5.12). The audio and subtitle chosen go as `audio_track_index` and
   `subtitle_track_index` (section 9.7).
2. Start answers `201` even when the decision is terminal. The client shows
   `terminal.message`. A retryable `session_expired` mints a new attempt.
3. After an uncertain response, the client may replay the identical body; the
   server returns the stored decision. Reusing an attempt ID with a different
   body is `409 idempotency_conflict`.
4. Treat `playback_plan`, `plan_id`, `plan_attempt_key`, stream URL, track
   inventory, subtitle artifact, and quality entries as opaque server output.
5. Construct one `ContentNode` for the plan and assign it to the `Video` node.
6. Set the explicit stream format from the plan delivery and container; never
   infer it from a URL suffix, because Silo media URLs need not have one.
7. Observe player state, buffering, position, duration, selected tracks, and
   error details, and translate them to route events and replans.

### 9.4 Media authentication

The first release keeps the default signed-URL mode, so sessions survive API
restarts, and advertises neither `header_authenticated_media_v1` nor
`authorized_media_origins_v1`. In that mode a plan's media URL is one of two
kinds:

- **On the configured server's origin.** These routes sit behind the server's
  authentication gate and answer `401` without a user. The signed `st`
  parameter they carry is a transport token that lets the server rebuild a
  session after an API restart; it does not replace account authentication.
- **On a proxy-node origin**, with a signed token in the path. That token is
  the credential.

The client sets `Authorization`, `X-Profile-Id`, and `X-Profile-Token` as
`HttpHeaders` on the plan's `ContentNode` only when the media URL is on the
configured server's origin, as the Android TV client does. Account credentials
are never sent to any other origin. Roku documents that the `Video` node sends
these headers to the server, but not whether HLS playlist, segment, and caption
requests carry them. The feasibility build must prove that every request
carries them, including after a seek.

Access tokens last eight hours by default (`auth.access_token_expiry`), and
on the configured origin they are the media's only credential: the media
routes check `Authorization` and ignore `st` while the session lives, so
segments and range requests answer `401` from the moment the token in the
content's headers expires. A proxy URL's path token lasts as long as its
plan (`expires_at`, 24 hours; the server signs both from a fixed
`MaxTokenTTL`, never from the access token). The access token is never sent
to a proxy, so its expiry decides nothing about a proxy URL: neither its
renewal nor whether a track change may keep it (hardware run 23, assumption
AG-213). The client cannot assume that new headers
reach a stream that is already playing, and protocol section 4.1
(`header_refresh: none`) says to refresh the token out of band and reload
the same URL with the new header. So the client renews the content's
credential:

- before a start or reload, inside the account session's refresh window
  (30 minutes before expiry, or halfway through a shorter lifetime);
- at the next local seek or in-place track change once the content's token
  is past that refresh time (a quiet moment: the content reloads anyway);
- 60 seconds before it expires, while playing, wherever playback is; paused
  content makes no requests and renews when it plays on;
- when the media answers `401` or `403`, or the content stalls or buffers
  once the credential has expired (a progressive original's refused range
  request raises no error).

A renewal refreshes the token through the single-flight coordinator and
reloads the current plan at the current position, or sends a
`seek_reanchor` there when the timeline does not allow a local reload (a
copy remux on a growing playlist, or outside a complete one's window) or
the credential is a proxy's path token. It excludes no route,
is not the plan's one transport reopen, and its rebuffering is not a stall
for Auto quality (section 9.7). On a growing copy remux the reanchor is the
lead-in one (section 5.7): its stream starts 10 s before the position and
the load at the position's segment. A local reload of the playing
remux's own playlist is not used instead: Roku's start on a playlist that
is still growing is the unreliable case (8 s late in run 9). Renewed headers that are refused
again before they play show the playback error with Retry. A renewal counts
as done only once a load with refreshed headers is scheduled: one needed
while a replan is in flight is carried by the load that replan's answer
brings, whatever its operation (section 9.6). Roku reports a
segment's status only inside `Video` error −5's text
(`…:last_err:401:…`), and a progressive original's inside error −1's,
after the URL (`…error response code:(<url>):502:…`); the client reads
both (hardware runs 8 and 10), so a media `5xx` after the first frame
reconnects (section 9.6) whichever error carries it.

If Roku cannot attach headers to every media request, the fallback needs a
server decision before implementation. `docs/playback-api.md` allows a media
element that cannot set headers to send the account token as a `token` query
parameter, and the server copies a manifest's query string onto its segment
URIs, so a token on the manifest reaches the segments. Protocol section 4.2,
however, limits media URLs to `seek` and forbids clients from composing URLs.
The profile headers would also need a header-free form, and the access token
would then appear in URLs that proxies and server logs may record.

### 9.5 Progress and stop

- While playing or paused, the client posts
  `POST /api/v2/playback/{session_id}/progress` with
  `{installation_id, sequence, position, is_paused}` every 10 seconds, as
  Android TV does. The server ends a session after about 45 seconds without
  any activity (start, a playable replan, progress, or media requests), about
  5 minutes when a proxy node serves the media, and 30 minutes when the last
  report said paused.
- An administrator can also have the server end a session that stays
  paused past a limit (`playback.paused_session_timeout_minutes`, 15 by
  default). Every start and replan advertises `paused_timeout_v1`, so
  progress and replans then answer `410 playback_session_paused_timeout`
  instead of an administrator's `410 playback_session_ended`. The player
  leaves either way, without a stop (the server already ended the session)
  or a new attempt, and after a paused timeout the screen it returns to
  shows "Playback stopped because it was paused for too long." Media from
  the configured origin answers `404` or `410` with no reason, so before it
  starts again the client asks the server with one progress post: a paused
  timeout or an administrator's end leaves as above, any other `410` leaves
  as below, and a `404` or any other answer starts again as before.
- Any other `410` to progress or a replan, including one whose body could not
  be read, also means the session is over: the player leaves the same way,
  and the screen it returns to shows "This playback session ended. Start
  playing again.", since the client does not know why it ended.
- `sequence` increases for every sample in a session. `applied`,
  `stale_sample`, and `replayed` are all success. `409 progress_conflict`
  means the client reused a sequence with a different sample, which is a client
  bug.
- Stop is `DELETE /api/v2/playback/{session_id}` with `{installation_id,
  stop_id}` and the final `{sequence, position, is_paused}`. `stop_id` is a
  UUID minted once (`roDeviceInfo.GetRandomUUID()`, lowercased, since the
  server accepts only the lowercase canonical form) and reused on every retry.
  `200` with `outcome: "replayed"` is success.
- The client deduplicates progress by attempt and session and never lets a late
  event from an old `Video` node update the new session. During a network
  outage it keeps only the latest unsent sample and sends that on recovery.
- After a reload of the same plan, positions count only once the new load
  plays; until then progress and the stop keep the saved position.
- A new attempt the client starts by itself (an ended session, a changed
  installation, a persistent conflict) opens paused when the viewer had
  paused. Retry and Play always play.
- Such a new attempt, and Retry, name the playing plan's `selected_tracks`
  with the file they belong to. After the server fell back to another
  version (the plan's `effective_media_file_id` is not the `file_id` the
  start sent), the start sends that file's ID, and the interim AAC rule
  reads that file's audio tracks from the watch projection. When the
  projection does not list that file, the start sends the original file
  and its tracks instead. It never pairs one file with another file's
  track IDs.
- A session that a start creates after its player has closed is stopped by
  the network task, which replays an uncertain start up to five times to
  find it. Back closes the player at once when its start got no clear answer
  (no response, or a `5xx`), and that start goes the same way; a start that
  may still be answered is waited for. A start the network task has not sent
  yet, because it waits for a stop or for capabilities, is dropped as soon as
  the player leaves it, and the player closes or goes on at once. A session
  the server no longer holds (a replan or progress post answers `404`) is
  stopped once, before the new attempt starts: a restarted server still counts
  its stream until that stop arrives, and would refuse the new attempt on an
  account limited to one stream. Every new attempt that replaces a session
  waits until that session's stop has been tried, for at most 15 seconds. The
  session the server no longer holds is never stopped later: an older server
  would rebuild it from its stored attempt and write that attempt's last
  progress over the newer session's position (hardware run 8, T2c); current
  servers do not. Nor is a start the player gave up for a newer attempt
  replayed, whatever its answer was, nor one that Back let go of once the
  viewer starts the same title again: a session it did create is left to the
  server's expiry (hardware run 9, T3d).
- A title's queued progress and stop jobs from an older session are dropped
  once a newer session of that title has a position queued or a progress
  post accepted, and while one session's job or live progress post for a
  title is in flight no other session's job or post for that title is sent:
  a newer session's post waits, in the order the posts came, for an older
  session's stop on its way, at most one request's timeout for each request
  ahead of it. A title is the content under
  one server, account, and profile: a job handed over after its identity
  has gone is released at once, with a logged reason, before it can queue,
  hold, or retire anything, and a progress answer for such an identity
  retires nothing.
- An account, profile, or server change waits up to 10 seconds while
  playback is in progress: starts and replans in flight answer, the current
  sessions are stopped with the old identity's credentials, and no new start
  goes out for it. Work left after that is dropped, never sent with the new
  identity's credentials.

### 9.6 Failure, replan, and route events

Replans use `POST /api/v2/playback/{session_id}/replan` with the v3 body plus
`installation_id` and a fresh `replan_request_id`. The `operation` is one of
`failure_recovery`, `seek_failure_recovery`, `seek_reanchor`, `track_change`,
`quality_change`, or `output_change`. For each replan the client:

1. echoes the exact `failed_plan_id` and `plan_attempt_key` from the server,
   and sends the `plan_attempt_id` it minted when it adopted that plan;
2. sends `attempted_plan_keys` (at most 16) and `attempt_count` (1 to 8);
3. for `failure_recovery` and `seek_failure_recovery`, sends `failure` with a
   classification of at most 64 characters, using the values the existing
   clients send, and a message of at most 512; track, quality, and output
   changes carry no `failure`;
4. executes the returned plan from a clean `Video` node state;
5. stops when the server returns a terminal result or the attempt limit is
   reached.

A track, quality, or output change may legitimately return a plan key already
tried. A network drop is recovered with a `track_change` that changes
nothing, never with `failure_recovery`, which would exclude a route that did
not fail. A media connection that failed is a drop whenever it fails, before
or after the first frame. Roku reports one in the `Video` error's text
(hardware run 14, with the lab refusing media): a transfer error from its
reader (`Transfer error: Failure when receiving data from the peer`, `Server
returned nothing`), a playlist it read empty (`mpr zero length playlist`),
downloads that failed on every variant (`Errors seen on all bitrates`, with
a `last_err` such as `961` that is not an HTTP status), a reset, or a
timeout; or as error −1 or −2, or the `http` category, without a status.
An HTTP status decides first, then a failed connection. A media error (−5)
that names a decoder, a codec, or something unsupported
(`decoder:video:unsupported profile`) is `decoder_failure` whenever it
comes. One that names no cause is the decoder's once media reached the
load; before any did, the connection is tried once (a reconnect), and if a
load fails that way again while the API answers, it is `decoder_failure`,
so the server can choose another delivery. While the API does not answer
either, it is part of the outage. After the stream
has shown frames, a media `5xx` (a gateway's `502` for a stopped server
included) and a stall while the API is unreachable are drops as well;
before the first frame those take the normal failure path. One outage lasts
from its first drop until a load plays, with "Reconnecting" shown
throughout: its first `track_change` goes at once, and when the plan that
brings fails again (a drop, or a stall), the next waits protocol section
6.2's delay (1 s doubling to 15 s). A `track_change` the server does not
answer is replayed on the same schedule: an answer of no response, `5xx`,
`408`, or `429` waits for the next try, and a `404` (such as after a server
restart) stops the lost session, then starts a new attempt at the position. Two
minutes after the outage began, without a load that has played since, the client shows "Can't
reach the server" with Retry, whatever its reconnects are doing then: a try
waiting, a replan the server has not answered, or a load that is not on the
`Video` node yet or still buffers (its media restarting the stall timeout).
An answer or a player callback that comes after it is ignored.

**Open item: the lead-in on a slowly grown remux playlist.** Section
5.7's lead-in reanchor (ask 10 s before the target, start the load at the
target, assign the content 1.5 s later) opened at the target on the
sandbox's small fixtures (W0-2, 14 of 14). On production (Roku Ultra,
Roku OS 16.0.4, 2026-11-01), a 69 Mbps 4K Dolby Vision copy remux served
through a proxy origin, with 10 to 22 MB segments that the server adds to
its `EVENT` playlist slowly, Roku opened every lead-in reanchor at the
stream's origin, position 0, 10.3 to 10.6 s short of its `PlayStart`: the
playlist had not grown past the target by Roku's first read, so Roku
ignored `PlayStart`. The seek forward to the start then landed 4.4 and
6.9 s in ("the seek to the start did not land"). Once, after a rebuffer,
the node also jumped back about 9 s by itself. A Watch Party's correction
reload no longer uses the lead-in (watch-party.md section 7.5). Ordinary
seeks on a copy remux to 10 s or more, a party's late join and barrier
there, and a resume's recovery keep it, until device runs on that remux
show what to do there. Under 10 s, section 5.7 drops the hold and plays a
late start on, since Roku joins a stream from 0 up to about 10 s in
(spike A1). The options are a longer hold before assignment, a forward
seek retried, or the server's complete playlist (Roku ignores
`#EXT-X-START` on a growing playlist, spike A1; section 5.7).

A media failure that arrives while a replan is in flight waits for that
replan's answer, which may retire the failed transport. A new plan replaces
the failed content with a new load; an in-place track change never keeps
failed content playing. An answer that leaves it in place (a refused change)
is followed by the failure's own recovery, at the viewer's seek target if
the viewer sought meanwhile. A session that ends or a viewer who leaves
during the wait ends it.

Route events go to `POST /api/v2/playback/route-events` with the v3 event,
`installation_id`, and a client-minted `event_id`. Only route events carry the
allowlisted `diagnostics` map. They are never retried; a `429` drops the
event. The first-frame event includes `first_frame_ms` in `diagnostics`,
except for autoplay starts such as Up Next.

The Roku client never constructs a transcode request, guesses a fallback URL,
or repeats a failed plan without telling the server. The Android TV client is
the reference for the client-side policy this section leaves open: one-shot
local retries before a replan, the stall timeout, repeated-key detection, seek
re-anchoring, and progress and stop retries. The stall timeout (20 s without
position progress) starts for each load when its content goes onto a stopped
`Video` node, not when its plan is adopted: the wait for the previous content
to stop (3.3 s in hardware run 10) does not count against a start. What the
client does to the player itself is never evidence: a reload, a content
swap, or a stop starts a new load (or ends the session), whose clock waits
for its own content, and what the replaced content reports belongs to the
load before. The client changes nothing on content the `Video` node has but
seeks, track selections, the caption mode and its suppression, pause, and
the node's size (section 9.7):
hardware run 19's player, closed by Roku after the client added a subtitle
track to it, reached the clock as a full buffer without output and sent
`decoder_no_output` for a playable original. A `finished` within 2 seconds
of one of those changes (a seek or pause excepted) is the client's doing
too, unless the load has played to within 5 seconds of the plan's runtime:
the plan reloads at the position as a credential renewal does (a local
reload, else a `seek_reanchor`), not as the plan's one reopen. Hardware run
20's content, stopped by Roku 0.17 s after the client selected its
subtitle again and before its first frame, otherwise reached the clock and
sent `decoder_no_output` 20 s later.

Every `failure_recovery` excludes the failed plan's route on the server,
whatever its classification, so neither a failed connection nor a slow
network that still delivers media may send one: in hardware run 14 a 30 s
media outage sent each new plan's first refused request to
`failure_recovery` and exhausted every route in 2 to 4 s. Media that reaches a node waiting for it (before the
load's first frame, or while it rebuffers) restarts the stall timeout while
the buffer still fills: a rise in `bufferingStatus.percentage`, or a
downloaded segment below a full buffer. A slow start or rebuffer therefore
waits, and with Auto selected Auto quality steps down after the first frame
(section 9.7); a rebuffer that nothing reaches is an outage, which this
timeout and the reconnect handle, never a step down. Roku reports no decoder counters, so a stall is
`decoder_no_output` only when the decoder had its media: the buffer was full,
or media arrived while the node reported playing, and 20 s passed without
position progress. A rebuffer is judged on its own media: what arrived while
the node played before it says nothing about an empty buffer, which is
starved rather than stuck. Any other stall is `transport_stall`, with the
plan's one reopen first, except during an outage, when it is a drop. Android TV restarts its clock on buffer growth only before its
decoder has input and reads a frozen decoder from its counters; a rebuffer
that keeps filling also waits here, because hardware run 11 lost a Dolby
Vision copy remux whose buffer was at 74% and filling, and a Dolby Vision
original 0.6 s before its first frame, to `decoder_no_output`.

### 9.7 Quality, tracks, and subtitles

- The quality menu displays `playback_plan.available_qualities` exactly as
  published and sends the selected label in a `quality_change` replan. It
  checks Auto only under an Auto preference; a saved resolution the plan
  reports no rung for checks no row and names itself on the Quality row
  (5.7).
- Lowering quality when playback keeps buffering follows the shared Silo
  design every client runs (silo-server
  `docs/design/2026-10-17-buffering-quality.md`), with the Roku specifics in
  `docs/buffering-quality.md`. `playback.bufferingQuality` is the shared
  controller and replays the vendored vectors
  (`tests/fixtures/buffering-quality/vectors.json`); `playback.buffering`
  turns the Video node's reports into its events. On Auto in Automatically
  (the default), two counted stalls within two minutes or one of 6 s, after
  a plan's 10 s grace, send a `quality_change` with `floor(delivered × 7 /
  10)`, then the undo card; a quality the viewer picked, or Ask first, gets
  the prompt; Never only reports. The request sets `bandwidth_estimate_source`
  to `"observed_rebuffer"`, so the server learns the estimate as this Roku's
  limit, only when the plan's segments arrived more slowly than it plays, or
  on a progressive plan (which Roku cannot measure) once it has played. It
  never sets that source after the Roku moved to another network while the
  plan played (`docs/buffering-quality.md` section 4.2).
- A wait is an outage, never a stall, while no media arrives: no
  `bufferingStatus.percentage` above the wait's last reading and no
  downloaded segment for 4 s on a progressive plan, 15 s on HLS, counted
  from the wait's start, and for a reconnect from its start until a load
  plays. Hardware run 15's cut original, its reading held at 2%, is an
  outage and never steps down. Buffering after the session's own seek is
  the seek's, a load of a plan that has played is a source reload, and
  neither counts; a reload has no grace of its own. Roku reports no
  buffered duration, so no wait is taken for the renderer's
  (`docs/buffering-quality.md` section 5.2).
- The session never queues a lowering behind a start or replan in flight;
  the controller watches the plan again a minute later. After a lowering,
  the client's own Auto replans repeat its estimate without a source until
  Restore quality, a quality change, or a new attempt (Retry, a restart),
  where the server plans under its learned limit. Only an initial Auto start
  sends a speed reading, and only with a current speed test
  (`docs/buffering-quality.md` section 5.4). Restore quality sends `learned_limit:
  "clear"`, owed to the next request when another replaces it; Never sends
  `"ignore"` on every request. A start that has not played lowers at its
  20 s deadline only when its segments arrived more slowly than it plays;
  otherwise, and on a second 20 s, the failure path runs.
- `buffering_quality_v1` and its fields go only to a server that
  advertises it, and `plan_summary` only to one with
  `playback_plan_summary_v1`. When the server also advertises
  `connection_recovery_v1` (in `/api/v2/playback/capabilities` `features` or
  a playback decision's `server_features`), `plan_summary.diagnostics` adds
  `clean_played_ms` and, once it reaches `120000`, `headroom_kbps`.
  `clean_played_ms` is continuous playing time since the latest of plan
  adoption, a counted `>= 1000 ms` stall, a pause (playing again opens a new
  window; finishing the content is not one), and an outage's start (`0` if a counted stall is in progress when
  the plan ends). `headroom_kbps` comes from HLS `downloadedSegment` reports
  in that window, whose tallies start again at the same points: the higher
  of the sustained rate over `>= 1000 ms` segments (when at least `1000 ms`
  accumulated) and `floor(0.4 * bytes * 8 / ms)` over the segments of
  `>= 256 KiB` whose own `DownloadDuration` is `>= 10 ms`, once at least 8
  of them took `>= 100 ms` in total (summed, where other clients take the
  union of receiving spans; the total is required, never raised to it).
  Each is clamped to `100..1,000,000` kbps and omitted below `100` kbps;
  progressive plans have no segment reports and omit `headroom_kbps`
  (`docs/buffering-quality.md` section 4.5).
- The ending plan's `plan_summary` is sent before the next start. ApiTask
  holds every `POST /api/v2/playback/start` and
  `GET /api/v2/playback/connection` while a `plan_summary` sent before it is
  in flight, at most `1000 ms`, then sends it whatever the summary's fate;
  nothing else waits. When the player sends a `plan_summary` carrying
  `headroom_kbps` for the Roku's own identity, `connectionRecovery()`
  replaces a held settled probe or unsent result that is still current,
  predates the clean window, sits below `bandwidth_probe_target_kbps` when known, and is
  outgrown by `headroom_kbps >= ceil(probe.kbps * 1.25)` with the reading
  the server records for it (a lower bound at `headroom_kbps` measured now),
  so the next start never sends the slow one. Later
  connection reads are adopted as the server answers them. Connection
  checks also run when playback exits after a constrained session (the
  adopted connection carries `learned_limit` or `retest_after`, or any
  loaded plan carried `playback_plan.bandwidth_limit`, tracked in
  `m.conn.planConstrained` separately from server reads until playback exit
  consumes it) and when a `retest_after` wakeup timer fires. `retest_after`
  overrides `provesLink` in both directions (suppressing automatic probes
  before `retest_after` and making a quick probe due at or after
  `retest_after` even while a settled probe is still current). The wakeup
  timer (`m.connWakeTimer`) is gated on `connection_speed_v1` (with
  `bandwidth_probe_url`), `bandwidth_probe_location_v1`, and
  `bandwidth_probe_automatic`, defers across the 60 s post-playback-start
  cooldown (`CONNECTION_AFTER_PLAYBACK_MS`) to the later of `retest_after`
  and cooldown expiry, and re-arms after reads or finished tests whenever
  `retest_after` remains pending (`docs/buffering-quality.md` section 5.4).
- Audio and subtitle selection send `selected_tracks.audio` or
  `selected_tracks.subtitle` as `{id, index}` in a `track_change` replan. `id`
  is the inventory's track identity and is required; `index` is sent only when
  the inventory provides one. A `track_change` never derives a combined
  subtitle ordinal; only a start does, from the watch projection (below).
- Neither the watch projection nor the plan gives audio tracks an `id`, so an
  audio change names the track by the server's address for it,
  `file:{effective_media_file_id}:audio:{index}` (playback protocol section
  8, as Android TV builds it), with `index` its position in the playing
  version's `audio_tracks`, the server's audio ordinal. The server refuses
  `index` alone (`TrackIdentityV3` requires `id`; hardware run 6). A start
  names Detail's audio pick by `audio_track_index`, which the start body
  accepts, for the version Detail read: the file Detail shows, which the
  player then starts (`nav.player.startFile`), pinned when its Version
  menu chose it. Under Auto, against a server
  whose capabilities list `codec_channel_ceilings_v1`, it names no audio
  track: the server resolves the profile's audio language and the series'
  or movie's remembered track, then, unless that remembered track decides,
  prefers a same-language main track this start's capabilities play
  unconverted over one it would convert (an AC-3 or E-AC-3 track over a
  TrueHD default), and the plan's `selected_tracks` names it. The version's
  `effective_audio_track_index` knows no device, so the start does not echo
  it, unlike tvOS (assumption AG-320). Against another server it names that
  index, else the track the profile's audio language and the device's
  codecs choose (section 8.5), so decision D-6 knows the track. If the
  effective track is surround Opus, or Opus that the container rule in
  section 9.2 rules out, it gives way to a same-language track that plays
  unconverted. The other kind keeps the
  plan's own `selected_tracks` member, since a `track_change` without a
  subtitle means subtitles off, or, while another `track_change` is in
  flight or waiting, the member that one asks for: an audio and a subtitle
  chosen before either's plan arrives are both requested.
- On an original (`original_http`, an MKV or MP4 the server sends as it
  is), Roku plays the audio track in the device's preferred audio
  language, not the container's default track, while the server plans an
  original only when the plan's track is that default (the client does not
  claim `client_selected_audio_track_v1`). At the content's first frame the
  player selects the plan's track in `Video.availableAudioTracks`. Roku's
  `Track` is the container's track number, which the watch projection does
  not give, so the track is found by language, and only when no other track
  on either list has that language; otherwise Roku's pick stands
  (assumption AG-663).
- A track or quality change the viewer asked for that the server refuses
  leaves the plan playing as it was, and a notice says so ("Can't switch to
  that track.", "Can't switch to that quality."). A `track_change` the
  server answers with a terminal whose reason starts with `subtitle_` (a
  subtitle no route shows) is refused the same way, with "This subtitle
  can't be shown."; any other terminal ends playback. A `track_change`
  waiting behind a refused one asks for the plan's own member in place of
  the refused one it took.
- A subtitle no route shows is never chosen: an inventory row marked
  `unplayable`, or, from a server that marks none, an embedded row with no
  codec and no `url`, `native_selectable`, or `hls_rendition` (a Matroska
  `S_TEXT/WEBVTT` track FFmpeg does not name), and on Detail a watch
  projection track that is embedded with no codec. The player's track list and Detail's
  Subtitles menu list it disabled, as Apple and Android TV do: dimmed,
  "Unsupported format" in its detail, and OK on it does nothing. Focus
  still reaches it, so the audio guide reads it. The preferences, a
  subtitle set aside for captions On, and a pick in Roku's `*` overlay
  never select it (assumption AG-655).
- The first release does not claim client-side audio selection within an
  original file; the server may choose a remux that makes selection
  deterministic.
- A start names Auto's subtitle, as the web app, Apple's players (iOS,
  tvOS, macOS), and Android TV's launches from the detail screen do (web
  `watchRouteHelpers.ts`, Apple `PlaybackSessionBridge`
  `initialProtocolV3SubtitleIntent`, Android TV
  `TvPlaybackFormatting.subtitleLaunchSelection`). This reverses the
  earlier decision to name none and let the first plan choose (assumptions
  AG-69 and AG-105, revised by AG-662). Under Detail's Auto, or a start
  without picks (a deep link or a phone's launch), the client
  applies the subtitle preferences (section 8.5) to the watch projection's
  `subtitle_tracks`, against the audio the start expects to play, and
  sends the result as `subtitle_track_index` on `POST
  /api/v2/playback/start`, so the first plan already carries it. On a copy
  remux that saves the reload a `track_change` after the first plan used
  to cost (section 5.7). The index is the server's combined ordinal:
  external files first, then embedded tracks, each in the projection's
  order (silo-server `classifySubtitleIndexV3`); downloaded subtitles come
  after both and are not in the projection. The start names only a text
  track, in a codec the server shows as text (silo-server
  `isTextSubtitleV3`): any other, teletext included, the server can only
  burn in or refuse, and the first plan decides it, so that captions Off
  can set it aside. It never names a track the server refused for that
  file this session. If the server answers the start with a terminal
  whose reason starts with `subtitle_`, the client starts again once
  without it, and notes the track as refused unless the terminal is
  retryable. Detail's pick still names its own ordinal, and Detail's
  Off names none. The first plan's inventory still decides: the client
  applies the preferences to it, against the audio that plan plays, and
  sends a `track_change` only when the result differs from the plan's (a
  burn-in, a downloaded subtitle, another version, or preferences that
  changed meanwhile). Detail's readout predicts that choice with the same
  rules over the version's tracks, which can differ from the plan's
  inventory when the server adds or leaves out a track.
  The ordinal reads each row's `external` flag. silo-server builds the
  projection's rows from the file record (`buildVersionSubtitleTracks`):
  the embedded tracks, each copying the flag stored on it, then the
  external files with `external: true`. Its scanner never sets that flag
  on an embedded track, so every embedded row reads `false`. If one ever
  read `true`, the start would name another track, and the first plan's
  check would move it to Auto's choice with one `track_change`, as every
  start did before.
- The Captions picker's options write Roku's `Video.globalCaptionMode`: Off, On, On
  replay (`"Instant replay"`), and, on Roku TVs (`GetModelType()` is `"TV"`),
  On mute (`"When mute"`). Choosing a subtitle track turns captions On when
  they are Off, choosing Off turns them Off, and choosing the selected track
  again only turns them back on. The client reads the mode as Roku's
  setting, `roDeviceInfo.GetCaptionsOption("Mode")`, at launch and on each
  caption-mode event, and never as `GetCaptionsMode()`, which Roku
  documents as reporting On mute as On while the TV is muted and Off while
  it is not (hardware run 17): muting and unmuting change no plan, and On
  mute stays checked whoever set it. Roku's first event after the client
  writes a mode can still report the mode before it (hardware runs 7 and
  17); that one event, within 3 seconds, is ignored.
- A subtitle the plan burns into the video (`subtitle.mode: "burn_in"`, for
  a bitmap track, since Roku claims no bitmap subtitle support) cannot
  follow Roku's caption mode, so the plan follows it instead. When the mode
  becomes Off, in the Captions picker or in Roku's own menus, or a burned-in plan
  arrives while it is Off, the client sends a `track_change` without the
  subtitle and keeps the track aside; when the mode becomes anything else
  while the plan has no subtitle, it asks for that track again. On replay
  and On mute show a burned-in subtitle all the time, so the Captions picker offers
  only Off and On while one is burned in or set aside. A track the
  preferences choose that only a burn-in can show is set aside at the first
  plan while captions are Off, instead of being requested. Nothing writes
  the caption mode at load.
- A track change in Roku's own `*` overlay is observed on the `Video` node.
  An audio change is matched to the version's track in its language,
  narrowed by codec when the language has several; a subtitle change is
  matched by the sidecar the player gave Roku, or, for an MKV original's
  own track, by its `container_track_id`, and for an HLS rendition by the
  name Roku lists for it (below). A match to one inventory
  track becomes a `track_change`; anything else is written back. A
  subtitle change Roku reports from the content's first frame until it
  settles 3 seconds later is Roku's own pick (an `AUTOSELECT` rendition,
  say), never a `track_change`; the check once the content settles sees to
  it.
- A newly returned plan replaces the entire previous track and subtitle state.
- Roku reads a content's subtitle tracks when the content loads. So the Roku
  client loads up to four text sidecars with each content, the plan's
  selected one first and then others from the inventory (`delivery:
  "sidecar"`, on the configured origin), and a `track_change` whose new plan streams the same media switches the
  `Video` node's subtitle track on the playing content instead of reloading
  it. The client selects a sidecar by the `TrackName` Roku lists for it in
  `availableSubtitleTracks`, the name that is, or else contains, the path
  the client gave it: Roku kept drawing the track the content loaded with
  when the client wrote its own path (hardware run 17). Roku then reports
  the sidecar by any name that contains that path: after the client wrote
  the listed name, `subtitleTrack` read the bare path (hardware run 20).
  While content is set up the client selects the sidecar unless Roku
  reports it selected, and it selects nothing on its own from the moment
  content starts until 3 seconds after its first frame; a viewer's choice
  is made when it comes. On MKV originals with text tracks of their own,
  Roku listed the tracks again about 1 second after the content started,
  with the file's own track (`mkv/3`) as `currentSubtitleTrack`;
  selecting the sidecar again there stopped the content before its first
  frame in 4 of 5 loads (hardware run 20). At the first position report
  after those 3 seconds, the client checks once per load what Roku
  reports. If Roku does not report the sidecar selected, or plays another
  track (another sidecar, or a track it found in the stream), the client
  selects the sidecar by its listed name once: after a reload that
  carried Arabic or Italian, Roku drew the file's English track or the
  English sidecar while the menus showed the choice (hardware run 21). A
  track Roku found in the stream gets that selection too, whatever its
  language: with the English sidecar chosen, Roku reported a file's only
  English track playing (ECP `ssa`) and drew nothing in 50 screenshots
  where the sidecar drew cues (hardware run 22), so Roku reporting such a
  track does not show that it draws it. A track Roku still plays instead
  3 seconds after that selection is logged and left, with no further
  selection on that load; that check waits for a track change on its way,
  as the one after a switch in place does. A `finished` right after it is the client's doing and reloads
  at the position (section 9.6), and the reload checks once again; after
  two such stops in a row with the same subtitle selected, the client
  makes no selection of its own for it until the viewer chooses a track.
  In either case the client tells the viewer with the notice "Can't show
  the selected subtitles.", which waits behind a busy status and goes if
  Roku reports drawing the subtitle or the viewer chooses a track first,
  and not again on a reload Roku still does not draw it on until the
  viewer chooses a track. Until
  Roku reports drawing it, or a plan selects no sidecar (Off, burned in,
  or in the stream), the track list and a phone's check no
  subtitle, and the track list reads "Not showing" on the chosen one, also when
  the server refuses a track change meanwhile; choosing it again reloads
  the plan's selection.
  A viewer's switch in place within the 3 seconds replaces the check with
  its own. Development builds log each `subtitleTrack` write and Roku's
  selected and playing tracks at debug level (listed names and `tmp:/`
  paths only). A
  switch to a sidecar the content does not carry, or Roku does not list,
  reloads at the position, as does one after which Roku still reports
  another of the content's sidecars (by any name containing its path, not
  a track Roku found in the stream) as the track it plays
  (`currentSubtitleTrack`) 3 seconds later; until that reload draws it,
  or if the server refuses it, the track list checks no subtitle as above. A
  track Roku found in the stream reported then is left, with the notice
  and the track list as above.
  That check waits for another
  track change the viewer made meanwhile: if the server refuses it, the
  switch is checked at the next position report; if it is accepted, its
  own selection is checked, or its new content replaces the check. The
  selected sidecar is listed
  first in the content's `SubtitleTracks`, so Roku's own pick by the
  caption language, before it lists the tracks, matches it. Content waits
  for its selected sidecar (the viewer's pick or Auto's) while it
  downloads or converts, up to 10 seconds, and 1 second for the others,
  except on a growing copy remux, which waits for none of the others: the
  playlist grows while the content waits, and the longer it is at Roku's
  first read, the further in Roku joins it, up to about 10 s (section
  5.7). While content waits, the `Video` node plays nothing and the busy
  capsule says
  "Loading subtitles…". Played on, the content before it would play again
  from where the new plan starts, and stopped seconds later it may be
  stopping while Roku opens it: on hardware run 24 the late reload below
  cost file A a 3.3–3.6 second stop and a second start on every start
  (17.9–19.5 seconds from the plan to the first frame), and its 10.24 MiB
  ASS sidecar was ready 7.8–8.3 seconds after the plan. Past the 10
  seconds, as for a first extraction of embedded text (21.8 to about 65
  seconds), the content plays without the sidecar while it downloads
  (assumption AG-219). The track list shows the plan's inventory, not the
  content's sidecars, so another sidecar that is ready only after the
  content was built still appears there, with no reload; choosing it
  reloads at the position, as for any sidecar the content does not carry
  (above). The selected sidecar downloads in a lane of its
  own, and the others take turns in a second one, so a selected track the
  server is still extracting holds none of them up, and at most two of
  ApiTask's transfers go to sidecars. Each download has 120 seconds. The
  server's extraction runs on after a download times out and keeps its
  result, so a selected sidecar that times out, or that a proxy in front
  of the server gives up on with a 502, 504, or 524, is asked for again
  from the same URL, which joins the extraction or gets the kept copy (a 3.1 GB MKV
  on the shared dev server's CephFS took 116 seconds cold and 1 second
  once cached, 2026-10-28), until 5 minutes have passed since its first
  download; then the notice "Subtitles are not available." shows. Each
  download starts at least 2 seconds after the one before, doubling to 30
  seconds, so a proxy that answers an error at once is not asked
  continually. The
  busy capsule says "Loading subtitles…" only until the content's first
  frame, since it holds every notice back: once the content plays without
  its sidecar, the sidecar loads quietly, and the track list keeps its row
  checked and reads "Loading…" on it and on Info's Subtitles until it
  arrives, by the reload below, or fails (assumption AG-651). A converted sidecar of the file's own embedded
  text tracks is kept for the rest of the app session, so content that
  carries it again neither downloads nor converts it (section 12.5,
  assumption AG-220). It is kept for the configured server's origin and
  the track's stream in the file (the `embedded_stream_index` its sidecar
  URL names), never for its place in the inventory, which a rescan moves;
  a track whose URL names no stream is not kept, and the cache is emptied
  when the session ends (assumptions AG-289 and AG-290). Content on
  the `Video` node never gets
  another track: when the client added a late sidecar to playing content
  (5.0 and 28.8 seconds after the pick), Roku listed only that track and
  closed the player (hardware run 19). So the content plays on without the
  subtitle, and the sidecar, once ready, is carried by one reload of the
  plan at the position: a local reload with the downloaded sidecar where
  the timeline allows one, else (a copy remux) a `track_change` that keeps
  the selection, as for a sidecar the content does not carry, once per
  subtitle in an attempt. A track change on its way when it arrives
  supersedes the reload; one the server refuses leaves it to follow. Content
  still waiting for the previous content to stop takes the sidecar before
  it plays. The same media is the same file, named in both plans by
  `effective_media_file_id` and `source.media_file_id`, played the same way:
  delivery, stream, `effective_recipe`, transformations, audio track, and
  timeline mapping, with subtitles rendered by the client or off. The stream
  URL is compared without its signed stream token, which the server renews
  in every plan of a signed-URL session and which carries the file's
  recipe: the `st` parameter on the configured origin, and the path token
  that ends a proxy node's direct-play URL (`{proxy}/stream/direct/{token}`).
  The URL's origin, proxy node included, and route still count, and so does
  the token of a proxy's remux or transcode route, whose job a new token may
  replace. A proxy keeps serving the old direct-play URL until its token
  expires or the session stops (the server checks the token's signature,
  expiry, and egress node, and a denied session). On hardware run 22's
  server, whose plans went through a proxy, every switch reloaded while
  the comparison kept that token. Any other plan reloads. The server picks
  the node again for every plan, round-robin over one counter that every
  client's starts and replans share, so with two or more proxies a switch
  lands on another node by chance (hardware run 23: 8 of 11 switches;
  run 24: every plan of file A). A Roku deviation keeps the content there
  too: a subtitle-only `track_change` (one the player switches in place)
  whose plan differs from the playing content's only in the proxy node
  that serves its direct-play URL keeps the content on its own node, since that node serves the old URL until its token expires
  or the session stops, and a node that goes away is a network failure
  the reconnect recovers from with a new plan (section 9.6). Everything
  else about that plan still has to match, and it still reloads when the
  player asked for a reload (a sidecar the content lacks, every audio
  change), for a quality change, for another route (a proxy's remux or
  transcode, whose job the server replaces), and once the kept URL is
  within an hour of its plan's expiry. Development builds log `kept the
  content on its proxy node` at debug level when it applies (assumption
  AG-218). The rule can go once the server keeps an original's node on
  an intent replan (section 14). Development builds log, at debug level, the name of every
  condition a `track_change`'s plan fails, with whether its stream is on the
  content's origin, never a URL, host, or token (assumption AG-212). The playing content keeps the URL, and token, it
  loaded with, and that URL's expiry and renewal; once that URL's plan has
  less than an hour left before its `expires_at`, the next such
  `track_change` or local seek reloads into the newest plan's URL instead.
  With no subtitle
  selected, the extra sidecars load only while Roku's caption mode is Off,
  because with captions on Roku would show one of them by the viewer's
  caption language; content built, or handed to the `Video` node, after
  captions came on carries none of them, even when they were downloaded
  for it. A plan that switches to Off in place also clears the
  `Video` node's subtitle track, and when captions turn on while the plan
  selects no subtitle and the content carries sidecars, the client sends a
  `track_change` that keeps the selection and reloads into content without
  them.
- Roku's caption font has no Chinese, Japanese or Korean characters, so the
  client draws those text tracks itself (`source/playback/paint.bs`,
  `components/player/captions/`). Selection stays with Roku: its track, the
  checks below, and the caption mode are the same, and only its drawing is
  suppressed. The track's language decides; a sidecar without one is judged
  by its text. The text is the SRT the content carries, or, for a track Roku
  takes from the stream (an MKV's own, an HLS rendition), the inventory row's
  `url`. The font is `GET /api/v2/subtitle-fonts/cjk/{region}` when
  `GET /api/v2/capabilities/subtitle-fonts` offers it: about 19 MB, fetched
  when such a track first plays and kept in `cachefs:` for later launches,
  for the server it came from.
  Until text and font are in, nothing draws; if either fails, or the server
  has no font, Roku draws as before.
- The client, not Roku, decides which subtitle Roku draws, including the
  text tracks embedded in an original's container, which no content can
  leave out. Whenever its caption mode is on and nothing it can draw is
  selected, Roku draws a track it picks by the viewer's caption language
  (`Video.currentSubtitleTrack`); hardware run 16 saw an MKV's own SRT drawn
  under Off. So the `Video` node's `suppressCaptions` (per node; Roku's
  caption mode is left alone) is set whenever the plan selects nothing Roku
  should draw: subtitles off, a burned-in subtitle, or a selected sidecar
  still downloading, failed, or off the configured origin. It is cleared
  only for the plan's sidecar on the content, selected by the `TrackName`
  Roku lists for it (above), and for the HLS rendition in the stream (a
  transcode's, or a copy remux's from a server that advertises
  `hls_remux_subtitle_renditions_v1`, assumption AG-316), and for the
  plan's native embedded subtitle (below). Roku's caption
  modes (Off, On, On replay, On mute) then govern only that subtitle, and
  Off in the track list shows none under any of them. An embedded text track the
  viewer chooses arrives as that rendition in those two cases, as Roku's
  own copy of the track on an MKV original (below), and otherwise as the
  server's extracted sidecar (its inventory `url`), as any other sidecar.
  The reload without carried sidecars when captions come on (above) is
  unchanged.
- Roku draws an MKV original's own SubRip tracks itself: it lists each as
  `mkv/<Matroska TrackNumber>` in `availableSubtitleTracks`, 35–90 ms after
  buffering starts and before the first frame, and the server records that
  number as the track's `container_track_id` (2026-10-29 native embedded
  spike on the Ultra, OS 16.0.4; Android TV matches Media3's Matroska track
  number the same way). Roku does not list Forced tracks, PGS, or any MP4
  track, draws ASS as plain text, prints ASS override tags such as
  `{\an8}` literally, and draws a hidden track instead of the selection
  when the file has a Forced track in the playing audio's language or a
  default-flagged bitmap track (a side-loaded sidecar is not overridden).
  So against a server that advertises `native_embedded_limitations_v1`,
  and only then, every start and replan sends client feature
  `embedded_subtitles_v1` and, on `original_http` alone, one
  `native_embedded` entry: container `mkv`, codec `subrip`, track identity
  `container_track_id`, no ASS styling or font attachments, and the
  limitations `forced_unlisted`, `hidden_track_preemption`, and
  `literal_override_tags`, which tell the server never to plan native for
  those tracks and files (instant-subtitles contract C2; assumptions
  AG-652 and AG-653). A server without the feature gets neither, since it
  would plan native for files Roku draws another track on. The client
  cannot see such an override itself: Roku reported the selected track as
  both selected and playing while it drew the Forced one, so the server's
  limitations are the only guard. A plan whose
  subtitle is `embedded` (mode `render`, no artifact) on an MKV original
  is shown by `mkv/<container_track_id>`: the content's `SubtitleConfig`
  names it, which selected it before the first frame, with `PlayStart`
  too, and `suppressCaptions` is cleared for it. Nothing downloads for it,
  nor for any inventory row the plan marks `native_selectable`, and the
  other sidecars are offered as above; the client makes no selection of
  its own when Roku lists the tracks, and checks once the content settles,
  as for a sidecar, by that exact name (`mkv/3` is not `mkv/30`). Those
  rows, the plan's own included, are tracks of the content (an `embedded`
  plan the client cannot name so, without a `container_track_id` or on
  another container, draws nothing and gets the notice "Can't show the
  selected subtitles."): a choice of
  one switches in place, writing `Video.subtitleTrack` `mkv/<id>` when the
  `track_change`'s plan streams the same media (a 150–250 ms rebuffer on
  the Ultra, no reload), and so do switches between them and the
  sidecars the content carries; a row without `native_selectable` follows
  the rules above. Off stays `suppressCaptions`: writing an empty
  `subtitleTrack` alone made Roku draw its own pick. After a switch, Roku
  still playing another of the content's tracks, native ones included,
  reloads as for a sidecar. An `mkv/<id>` picked in Roku's `*` overlay is
  a `track_change` for the embedded row with that `container_track_id`:
  in place when the content plays it natively, else a reload, and Roku
  draws its own copy until the plan arrives; one no row names, and the
  plan's own row drawn from its sidecar, is written back.
- Against a server that advertises `hls_subtitle_renditions_all_v1`, and
  only then, every start and replan sends that client feature too (beside
  `hls_subtitle_renditions_v1`, which every request sends, and
  `hls_remux_subtitle_renditions_v1` when the server advertises it, which a
  copy remux needs). The server then lists every embedded text track it
  can index as a WebVTT rendition of an HLS plan's stream, in one group in
  inventory order, `DEFAULT=YES` only on the selected one and none under
  Off, and gives each listed row an `hls_rendition` with its `NAME` and its
  1-based `index` in the group; a `track_change` among them, or to Off,
  gets a plan for the same media, which keeps the stream, its URL, and its
  generation (instant-subtitles contract C3; assumption AG-654). Those
  rows are tracks of the content, like an MKV's own, and download nothing.
  Roku names a stream's WebVTT renditions `webvtt/<n>`, numbering the
  playlist's `DEFAULT` first and the others after it in playlist order
  (2026-11-01, the TCL). The client takes each row's name from Roku's
  list by `Description` = `NAME` first, then `webvtt/<n>` by that
  numbering, from the rendition the stream marked `DEFAULT` when it
  started (the plan's own on a new stream, kept through in-place changes,
  reopens of the content for a credential renewal or a recovery, and
  reloads that stream the same media), only when Roku lists that
  track in the row's language (its primary subtag) and not with a
  description that names another of the stream's renditions, so that a
  numbering of Roku's own cannot put another track on the plan's row. A
  number whose language another rendition shares is ambiguous, as the
  language does not tell those apart; for the plan's own on content that
  opened on it, that number is `webvtt/1`, the track it opened on, and the
  check once the content settles finds it drawn rather than switching
  away. The client logs `Roku's names for the stream's subtitle
  renditions` with how each matched. A rendition matched
  neither way has no name: the client writes nothing for it, the check
  once the content settles included, switches to it only by a reload, and
  leaves the plan's own to the playlist's `DEFAULT`; if Roku names the
  plan's own only after the content settled, the client checks it again
  at the next position report. The content starts on the playlist's
  `DEFAULT`, with no `subtitleTrack` written at load or at Roku's listing;
  once it settles the client checks the plan's rendition as it checks a
  sidecar and selects it by that name if Roku shows another, as after a
  reload of a plan switched in place, whose playlist still names the first
  track. Left alone, Roku opened new content of such a stream on its own
  rendition in the caption language, English, whether the playlist's
  `DEFAULT` named the plan's Chinese track or the plan selected an Arabic
  sidecar, and kept it until the check 3 seconds after the first frame
  (2026-10-31 regression run on the Ultra). So new content whose plan
  selects a rendition opens on it by Roku's number (content
  `SubtitleConfig`): `webvtt/1` on a new stream, where the server marks
  that rendition `DEFAULT=YES`, and its place after the stream's own
  `DEFAULT` on a stream the server keeps; on the TCL Roku named the
  `DEFAULT` rendition `webvtt/1` and the others `webvtt/2` onwards in
  playlist order, and played the plan's Chinese rendition from the first
  frame (2026-11-01). When Roku's listing names the plan's rendition
  otherwise, as on a reload whose stream kept another plan's `DEFAULT`,
  and when the plan selects a sidecar, which a `SubtitleConfig` naming it
  did not keep Roku off English, the content draws nothing until the check
  (`suppressCaptions`), and subtitles there show from it, on the plan's
  track. So does content whose plan selects a sidecar on a stream the
  server kept from a plan with a single rendition, whose `DEFAULT` Roku
  drew until the check (2026-11-01 regression run). A switch in place writes `Video.subtitleTrack` to the listed name.
  Off stays `suppressCaptions`: every rendition is `AUTOSELECT=YES`, and
  Roku would otherwise show one by the caption language, so a start with
  subtitles Off under caption mode On draws nothing. Content with a
  rendition selected carries the other sidecars only while captions are
  Off, as content without a subtitle does, since until the client selects
  the rendition Roku could show a sidecar by the caption language. A
  `webvtt/<n>` picked in Roku's `*` overlay is a `track_change` for its
  row, in place, when the content lists it under that name; any other is
  written back, since Roku's number alone does not say which rendition it
  is.
- A subtitle Search Subtitles downloads (section 5.7) reaches playback only
  through a plan, never through a URL the client builds (tvOS synthesizes
  the session's stream URL for it). The server announces no provider
  download in realtime, but every plan lists the file's stored subtitles
  again, after the file's external and embedded tracks, as `source:
  "downloaded"`. So, unless the playing plan lists it already, the player
  sends a `track_change` that keeps the plan's audio and subtitle (in
  place when the content carries that subtitle, so the content plays on),
  or waits for a `track_change` already on its way. In the first plan
  after the download it finds the inventory row whose `sync_key` is
  `stored-{id}`, the download's `subtitle.id`, else the one downloaded
  row in the result's language that the plan before the download did not
  list, and chooses it as the track list chooses a subtitle: a `track_change`
  naming its `track_id` and `combined_index`, captions On, and, since the
  content does not carry it, a reload at the position. It counts as
  added, and the panel and the menu close, only once a plan selects it; a
  refused choice, a plan that selects another track, or no such plan
  within 30 seconds says it was saved and is listed under Tracks. A plan
  after the refresh that does not list it, a refused refresh, a plan of
  another file, or no plan within 30 seconds leaves it stored for the
  next time the file plays, and the panel says so (assumption AG-492).

Subtitle artifacts are authenticated resources on the API origin, even when
media comes from elsewhere; there is no signed subtitle URL. Sidecars use
absolute source timestamps, and a VTT receiver can request `timestamp_offset`
when it cannot map its video clock.

Roku documents side-loaded SRT and TTML files, and WebVTT only inside HLS.
The feasibility build tests, in order:

1. the plan's WebVTT sidecar URL as a `Video` subtitle track, with the
   `ContentNode` headers;
2. original SRT through the `subrip_sidecar_v1` feature, which covers external
   and downloaded SRT tracks only;
3. downloading the sidecar through the API client into bounded `tmp:/` storage
   and supplying the local file.

Each path is tested for direct and HLS playback, seeking, resume offsets,
Unicode, position, and Roku caption-mode changes. If none works reliably, the
fallback requires a coordinated server contract change before implementation.

The third path is the one that shipped: the client downloads the plan's
sidecars on the configured origin into `tmp:/` and gives Roku local SRT
files (section 12.5). Every build declares, for `original_http` and `hls`
(`source/playback/capabilities.bs`):

- `sidecar_text`: true (false only on the disabled `progressive` delivery);
- `embedded_text`: false, also beside `original_http`'s `native_embedded`
  entry, which is the whole claim (above);
- `ass_styling`: false;
- `embedded_bitmap` and `sidecar_bitmap`: false;
- `font_attachments`: false.

With `sidecar_text` advertised, the server sends an ASS/SSA track that
arrives as a sidecar as its extracted `.ass` (assumption AG-216), which the
client converts to SRT cues on the device, text and timing only (section
12.5); an embedded one carried as an HLS rendition (above) is converted to
WebVTT by the server. Bitmap subtitles request a server burn-in. The client
respects Roku's global caption mode and caption style settings instead of
creating a second competing caption preference.

### 9.8 Markers and next episode

`GET /api/v2/watch/{id}` returns `marker_segments` for each file version: an
ordered list of `{kind, start_seconds, end_seconds}` with kind `intro`,
`credits`, `recap`, or `preview`. A kind may occur more than once; the client
skips only the active range. Every range of the four kinds is a band on the
scrubber (section 5.7). Intro ranges drive the skip button and automatic
skip (section 5.7) according to `playback.intro_skip_mode`. Recap and credits
ranges drive Skip Recap and Skip Credits, with `playback.auto_skip_recap` and
`playback.auto_skip_credits`. Preview ranges have no skip control.

The client reads the markers of the version it plays. A server without
`marker_segments` still sends each version's single `intro`, `credits`,
`recap`, and `preview`, which stand in. Ranges of an unknown kind, with a
negative start, or ending at or before their start are dropped. A range
holds positions from its start up to, not including, its end; when ranges
of one kind overlap, the one that started last is active.

The next episode is resolved as the Android TV client does, when an episode
starts playing. The client loads the current season's episodes, then, when
nothing follows the episode there, the season list and the next regular
season (specials are skipped). A failed read of any of them offers no next
episode and marks the lookup failed, as tvOS's does, so Up Next then offers
no On Deck item in its place. The next episode is the smallest (season, episode) after the current
one in that combined list: the current episode need not be listed, gaps in
the numbering are passed over, and from the specials (season 0) playback
moves through the later specials, then into season 1. The next regular
season is the lowest-numbered season above the current one; if its list is
empty, later seasons are not tried. The client reads the season list and
the next season only when the current season has nothing after the episode,
which gives the same answer with fewer requests. The countdown and autoplay
follow section 5.7 and `playback.auto_play_next`.

## 10. Deep links and certification

### 10.1 Deep links

Public Roku apps with video must support deep linking for every media type and
Direct to Play (criteria 5.1 and 5.2). The manifest sets
`supports_input_launch=1`. `Main(args)` and in-app input events accept
`contentId` and `mediaType`, validate them, and:

- play a movie or episode directly, resuming from the server position, without
  a resume prompt;
- for a series, play the series' play target episode directly
  (`play_content_id`, section 8.3), as Roku's smart-bookmark rule requires;
- treat a season like its series (Roku Search no longer sends season links);
- for `mediaType=live`, read `contentId` as a Silo channel ID. Check
  `GET /api/v2/tv/capabilities` and `GET /api/v2/tv/channels/{id}` as
  the acting profile before opening playback. Scheduled stations use the
  channel tuner and live stations use the server session. The link accepts
  no stream address. Returning to the guide or rebuilding it after memory
  pressure never starts the link again;
- defer the destination through on-device sign-in when no session exists;
- fall back to Home at launch for an invalid or inaccessible link. A missing
  channel under an existing profile with TV access opens the guide with a
  notice. A failed lookup preserves any player already on screen.

A deep link may not show the profile picker, and Roku's deep-linking rules
forbid a child profile as its default. When no profile is open, the client uses
the most recently used non-child profile on this device, else the account's
first non-child profile, skipping PIN-locked profiles whose token this device
does not hold until Roku says whether a PIN prompt is allowed; if that profile
cannot see the content (`403`/`404`), it tries the next allowed one, and when
none can, it stays on Home. While a profile is open, a deep link keeps it.
Profile Selection does not apply to a deep link, which never shows the
picker, nor Change Account in its place (section 7.5): the profile rule
runs on the account used last, and a link that ends before a profile opens
gives the viewer that screen back. Under Every Time and the timed choices
the device holds no profile token at launch, so PIN-locked profiles are
skipped. Content IDs are opaque Silo identifiers and
must not embed a server origin, access token, profile ID, or title metadata.

### 10.2 Certification materials

Certification needs:

- a test account on a Silo server Roku's reviewers can reach from the public
  internet, seeded with a movie, a series, and an episode for the deep-link
  sample parameters, with a stated expiry date for the credentials;
- Roku Static Analysis with no errors, App Behavior Analysis (public app only),
  and the Deep Linking Tester;
- store artwork, privacy policy URL, and age rating;
- testing on several current devices with materially different memory and
  playback capabilities.

A Roku Search feed and Continue Watching integration are not required; Roku
requires Continue Watching only above 5 million monthly streaming hours in the
U.S. or 1 million elsewhere. Criterion 4.15 bars using the device as a proxy or
relay; the SiloControl receiver serves only the app's own playback
([`silocontrol.md`](silocontrol.md) section 2.2). Since 2026-10-15 Roku's ECP
page forbids sending ECP commands from phone apps, and Static Analysis blocks
apps that contain code to send them, so no Silo app may launch or key the
Roku through ECP.

Questions for Roku before public submission:

1. May the public app connect to LAN HTTP origins, and what disclosure is
   required?
2. May a deep link prompt for the remembered profile's PIN, or does that count
   as a disallowed screen?
3. Is a reviewer test server with seeded content sufficient for a self-hosted
   client with no global catalog?

## 11. Security and privacy

- Accept API and media URLs only from the configured Silo server and opaque
  server-issued playback plans. Never add a general URL player.
- Reject URL schemes other than HTTP and HTTPS.
- Never follow an HTTPS-to-HTTP downgrade as an automatic recovery action.
- Do not log or display credentials, tokens, PINs, signed query strings,
  media URLs, or complete authenticated response bodies.
- Sign-out and server changes clear tokens, profile state, and cached personal
  metadata. Sign-out clears credentials even when the server is offline.
- Do not use the Roku serial number, advertising identifier, or household
  account identity as Silo's installation ID.
- Do not add analytics, crash reporting, advertising, or third-party tracking
  SDKs without a separate privacy and dependency review. Diagnostics reports
  (section 11.1) go only to the Silo project's own collector, only when the
  viewer sends one.
- Images and metadata remain bounded in memory and are dropped on account,
  profile, or server changes so one identity cannot see another's cache.

### 11.1 Diagnostics log and reports

Android TV and tvOS send diagnostics reports to Silo Diagnostics
(`https://diagnostics.siloserver.org`, the `Silo-Server/silo-diagnostics`
collector) under the client-diagnostics v1 contract. Roku does the same,
with `platform` `roku` (section 14), hosted only:

- **Profiles.** Only a signed in profile with an explicit `is_child: false`
  in the latest profile list fetched for this account session can record
  logs, receive a crash prompt or send a report. A saved list alone cannot
  enable diagnostics. Borrowed SiloControl sessions suspend all three.
  Main consumes the previous
  launch's adult marker in both the registry and `cachefs:` before the
  scene starts. ApiTask updates both before publishing a profile change.
  If either is missing, reports exclude the previous exit and logs. Roku's
  console can span profiles, so reports omit its text.
- **The log.** Every `log.*` call, at every level and in release builds
  too, is posted from its thread to the render thread on an
  `roRenderThreadQueue`, without a rendezvous (`source/util/log.bs`).
  AppScene discards calls outside adult sessions and hands the rest to
  `DiagnosticsTask` every half second, at once
  for a warning or an error (`components/AppSceneDiagnostics.bs`). The Task
  writes them as contract lines (`source/diagnostics/line.bs`): the
  category follows the tag, registered fields become `attrs` with their
  registered type, the rest follow the message as `key=value`, and a field
  named for an identity or credential is left out. It appends them to this
  launch's file in `cachefs:`, which Roku keeps across launches, so the
  launch a crash ended can be reported from the next; each launch keeps at
  most two 512 KB files. Lines still waiting on the render thread when the
  app stops are lost.
- **Privacy rewrite.** The collector flags a report when any string in it
  reads as an address, an identifier, a credential, or a private route
  (`silo-diagnostics` `src/privacy.ts`). `source/diagnostics/scrub.bs`
  rewrites each string so none of its patterns is left: URLs become
  `https://redacted.invalid` and their path; numbers, UUIDs, and opaque or
  hex runs in a path become `{id}`; IP, IPv6, MAC, and host:port become
  `{ip}`, `{mac}`, and `{addr}`; a key reserved for identities loses its
  value; dotted words use a middle dot; long numbers are grouped;
  context words such as "server" before a word that would read as a host
  are shortened ("srv"); non-ASCII text becomes `~`. A corpus of every log
  message in the app, targeted cases, and 3,000 random strings passed the
  collector's own check after the rewrite (2026-10-31).
- **Instrumentation.** Besides each component's own lines: every API
  request with its method, path, status, duration, and outcome; each screen
  shown and its route; the player's `Video` states, downloaded segments
  (timing, size, bitrate; never the URL), and buffering start and end; how
  the last launch ended when an adult was active at exit
  (`roAppManager.GetLastExitInfo`, Roku OS 13); the
  launch's app, OS, and model; platform events; and a heartbeat with memory
  use every minute.
- **Reports.** Settings > Diagnostics (section 5.8.1) sends a report after
  the consent notice (`consent.mode` `manual`). When the last launch ended in
  a crash, a timeout, or an exit Roku forced (memory, low resources), Home
  asks once, two seconds after launch completes, as Android TV does ("Silo
  Closed Unexpectedly", Don't Send or Send Report; `prompt`); Back counts as
  Don't Send. The report then has `report.type` `crash`, `hang`, or
  `abnormal_exit` and a `crash` object from the exit record (`source`
  `exit_info`, `provenance` `post_restart`). Each report holds
  `manifest.json`, `device.json` (model, display, HDR, codec and audio
  support, memory, locale, network type; no serial, advertising ID, device
  name, or network name), and `logs.jsonl` with this launch's adult lines
  and the previous launch's adult lines when both markers were present.
- **Transport.** `DiagnosticsTask` checks the collector's capabilities
  (`collector_id` and notice version), registers a pseudonymous installation
  once (`POST /v1/installations`; no Silo credential or header goes to the
  collector), creates the report, uploads the bundle with `PUT`, and watches
  it for 30 seconds. The bundle is a canonical USTAR archive in one gzip
  member of stored deflate blocks, since Roku has no compressor
  (`source/diagnostics/bundle.bs`); the collector inflates it like any
  other. Its own registry section (`silo.diagnostics`, 1 KB) keeps the
  installation credential, up to five report IDs for Delete Sent Reports
  (including requests that started but lost the reply), and the last exit already
  reported or declined. Deletion uses the installation credential and
  works without an adult profile. Development builds take
  `diagnosticsCollector`, `diagnosticsSend`, and `diagnosticsCrash` ECP
  parameters ([`development.md`](development.md)).
- **Hardware, 2026-10-31 (TCL 55R625, Roku OS 15.3.4).** Reports from
  Settings and from the crash prompt reached `ready` on a local collector
  with every validation check passing and no privacy flags; the bundle
  upload sent its length; `cachefs:` kept the last launch's log across a
  relaunch; `GetLastExitInfo` gave `EXIT_BRIGHTSCRIPT_CRASH` and its time.
  Its `console_log` held only Roku's own "Exiting" line, with or without
  `run_as_process=1`, so the crash object carries no BrightScript error
  text.

## 12. Testing and release evidence

### 12.1 Automated tests

Rooibos unit tests cover:

- URL normalization and resolution;
- `system/info` gating and the "server update required" path;
- JSON model decoding with missing, null, extra, and malformed fields;
- Problem Details decoding and the `401`, `409`, `422`, `429`, and `503`
  handling in section 6.4;
- auth refresh single-flight and one-retry limit;
- profile/PIN header composition and PIN lockout handling;
- navigation-stack and focus-restoration reducers;
- playback-v3 request serialization and response fixtures;
- `installation_id` handling, progress sequencing, and stop idempotency;
- exact preservation of plan IDs, attempt keys, track IDs, and URLs;
- replan operation selection and error classification;
- progress deduplication and old-session event rejection;
- marker-range and next-episode selection;
- deep-link parsing and authenticated deferral;
- secret redaction.

### 12.2 Fixtures

Fixtures are copied from the Silo server repository, not from another client.
Wire shapes come from `contracts/api/v2/fixtures/`, including the
`playback_*.json` files for capabilities, start, progress, replan, route
events, and stop. `internal/playback/testdata/protocol_v3/conformance_matrix.json`
supplies planner and replan scenarios only; that directory's request and error
files use the v1 envelope. `tests/fixtures/SOURCE` records the server commit
the fixtures came from. Do not hand-simplify fixtures until they no longer
exercise the real wire shape.

### 12.3 UI parity review

Each first-release screen is compared side by side with the tvOS and Android
TV apps on the same server and profile. Differences are fixed or listed in
section 5.9.

### 12.4 Real-device matrix

At minimum, validation needs:

- a currently supported 512 MB HD device;
- a mainstream 4K/HDR streaming player;
- a Roku TV or a materially different audio/output path;
- the current Roku OS and the minimum supported Roku OS where obtainable.

Each device runs:

- cold/warm launch, logout, token expiry, profile PIN, and server replacement;
- long Home rows, large grids, fast directional navigation, and image failures;
- H.264/AAC direct play;
- HEVC and VP9 eligibility where supported;
- HLS remux and transcode;
- AC-3/E-AC-3 fallback and output-route changes;
- seek, pause/resume, Replay, long playback across a token refresh, and API
  restart during playback;
- quality, audio, subtitle, and forced burn-in replan;
- skip markers and next-episode countdown;
- Unicode metadata and subtitles;
- memory-monitor events and app resume;
- valid, invalid, inaccessible, and unauthenticated deep links.

Tests wait on player or API state and never use a fixed sleep as their success
condition.

### 12.5 Captions and accessibility matrix (proposal)

**Proposal, pending the project owner's review** (assumption AG-173). Once
accepted, this is "the chosen supported matrix" of section 13's Milestone 3
criterion. The tables describe what the client does today (sections 5.7 and
9.7; implementation plan sections 4.9, 6.8, and 6.10); the last paragraph
records the Audio Guide gaps closed for Milestone 3 and proposes the ones
accepted for the first release.

Cohorts are classified from probes: Roku TV (`GetModelType()` is `"TV"`),
4K player, and HD player, which includes the 512 MB devices. A row is
supported once it passes on each cohort it names, on the section 12.4 devices
and Roku OS versions, in a release build. Evidence names runs in
`docs/hardware-evidence.md`; nearly all of it comes from one Roku TV and dev
builds.

Subtitle sources:

The rows below say how each source reaches Roku. Chinese, Japanese and Korean
text tracks take the same routes, but Silo draws them (section 9.7), and
downloads the server's font once and, for a track Roku takes from the stream,
its text.

| Source | What the viewer gets | Cohorts | Evidence |
| --- | --- | --- | --- |
| External or downloaded SRT | The original file (`subrip_sidecar_v1`), downloaded to `tmp:/` with its cues moved onto the plan's timeline and their ASS override tags (`{\an8}`) removed, shown as a Roku SRT track | All | Roku TV: runs 1, 4, 6 (T3), 7 (T1d); tag removal headless only |
| Embedded SubRip in an MKV original, against a server that advertises `native_embedded_limitations_v1` and plans it native | Roku's own copy of the track, `mkv/<container_track_id>`, selected by the content's `SubtitleConfig` before the first frame and switched in place by `Video.subtitleTrack`; nothing downloads. The server keeps Forced tracks, files whose hidden track Roku would draw instead, and tracks with ASS override tags on the row below (section 9.7; assumptions AG-652, AG-653) | All | Ultra: the 2026-10-29 native embedded spike, with a throwaway channel. Roku TV: the 2026-10-30 end-to-end run in this app (a native start; a Forced-track file as a sidecar); in-place native switching not yet run in this app |
| Embedded text on an original that is not planned native, or on a copy remux from a server without `hls_remux_subtitle_renditions_v1` | The server's WebVTT sidecar, shifted with `timestamp_offset` and converted to SRT; "Loading subtitles…" while new content waits for it, up to 10 seconds, and "Loading…" in the track list once the content plays, until the server's first extraction ends (assumption A-15; asked for again after each 120-second timeout for up to 5 minutes, AG-651), then one reload at the position carries it (section 9.7). Roku never draws the container's own copy of the track (`suppressCaptions`, section 9.7), so Off shows none under any caption mode | All | Roku TV: runs 1 (first extraction about 65 s), 4; run 16 (T2l) failed before `suppressCaptions`, not yet re-run; run 19 (T6) stopped when the sidecar came, before the reload (AG-201), not yet re-run |
| Embedded text on a transcode, or on a copy remux from a server that advertises `hls_remux_subtitle_renditions_v1` | The WebVTT rendition inside the HLS stream (`hls_subtitle_renditions_v1`, with `hls_remux_subtitle_renditions_v1` for a remux), which Roku shows while captions are on. Against a server that also advertises `hls_subtitle_renditions_all_v1`, every embedded text track the server can index is a rendition of the stream, switched in place by the name Roku lists for it, Off included, with no download (section 9.7; assumption AG-654) | All | Roku TV: run 4 fetched a transcode's rendition; its cues were not checked; the 2026-10-30 end-to-end run drew a remux's cues from 22 listed renditions, switched among them in place, and turned a transcode's subtitles on from Off in place. Ultra: a remux's rendition played (assumption AG-316); its cues were not checked |
| ASS/SSA | As a sidecar, the raw `.ass` (assumption AG-216), converted to SRT on the device: text and timing only; styling, positions, effects, and drawings are dropped, and a sign repeated per frame or layer is one cue. An embedded track on a transcode, or on a copy remux from a server that advertises `hls_remux_subtitle_renditions_v1`, arrives instead as the stream's WebVTT rendition, converted by the server (row above) | All | Roku TV: runs 24 (T1, a 10.24 MiB typeset track converted on all 16 starts and picks, cues drawn as plain text) and 26 (T2, reused in the session and converted again after a relaunch); runs 22 and 23 refused that track by size before converting it |
| Bitmap (PGS, VobSub) | Burned in by a server transcode, following captions as Off or On only (section 9.7) | All | Roku TV: runs 4, 6 (T3) |
| Forced subtitles | As their format; shown only while captions are on (assumption AG-75) | All | Roku TV: run 6 (T7) |

A content carries at most four text tracks, each at most 20,000 cues and,
as downloaded, at most the sidecar budget: an eighth of the memory the app
has free when the download starts (`roAppMemoryMonitor`), between 2 MiB
and 16 MiB, or 8 MiB when that cannot be read. Implementation plan section
4.8's 2 MB, which every other response body keeps, stopped a typeset ASS
track (the server serves an embedded ASS track as extracted, at any size)
on every start of a title in hardware run 22, and run 22's 8 MiB stopped a
10.24 MiB one in run 23. The client reads a sidecar in 256 KiB pieces, cut
at whole characters, so its memory holds at most the cues it keeps, and
the file's size costs `tmp:/` space, which Roku counts as the app's memory,
until it is converted and deleted (assumptions AG-210 and AG-214). The
SRT it is converted to goes when the player closes, but for a file's own
embedded text tracks, which the client keeps for the rest of the app
session (section 9.7): at most 4 MiB and 32 files of `tmp:/`, the least
recently used going first, never one that content carries, and only those
once Roku's memory level reaches pressure (assumption AG-220). The player
keeps the cache's index on the render thread, where Roku refuses
`roFileSystem` (hardware run 25), and its subtitle Task does the file work;
a kept file it finds gone is downloaded and converted again (assumption
AG-236). An
ASS track's drawings and its events with no text once their tags are
removed are dropped as they are read, and the events a sign repeats per
frame or layer become one cue. A larger selected track shows "Subtitles are
too large to show.", one that fails to download or convert shows
"Subtitles are not available.", and playback continues without it. Not supported in the first release: styled
ASS, subtitles drawn by the client from bitmaps, font attachments, and
captions carried inside the video stream (CEA-608/708), which the server's
inventory does not list. Cues are verified in Latin script and in Chinese,
Japanese and Korean (section 9.7); other scripts are not claimed until tested
(section 5.9 records the same gap for titles).

Caption modes and styles:

| Behaviour | Cohorts | Evidence |
| --- | --- | --- |
| The Captions picker's Off, On, and On replay write `Video.globalCaptionMode`; On with no subtitle selected reloads without the carried tracks | All | Roku TV: run 7 (T1e, T8) |
| The Captions picker's On mute | Roku TV | Roku TV: run 7 (T1e) failed once in three; the fix is unchecked on hardware |
| Choosing a subtitle turns captions On from Off, choosing Off turns them Off, and nothing writes the mode at load | All | Roku TV: runs 6 (T3), 7 (T1d) |
| A mode changed in Roku's own menu is followed the same way, and a burned-in subtitle follows Off and On | All | Roku TV: run 6 (T3), partly |
| Replay in On replay shows captions for the replayed span | All | Roku TV: run 6 (T3) |
| Roku's caption style settings apply to every track Roku draws; the client sets no style and drops the source's. Tracks Silo draws (section 9.7) follow the text and background settings except the font and edge effect | All, except burned-in subtitles | None |
| Chinese, Japanese and Korean text tracks draw in the server's font, under caption modes On and On replay | All | Roku TV: 2026-12-22 (direct play, external file, HLS remux and transcode, Off) |
| A track chosen in Roku's `*` overlay during playback becomes a `track_change` or is undone | 4K and HD players; a Roku TV opens its own menu (section 5.9) | None (implementation plan test H15) |

Audio Guide (the client never reads whether it is on; Roku speaks only when it
is):

| Behaviour | Cohorts | Evidence |
| --- | --- | --- |
| Roku's keyboards and PIN pad speak themselves | All | None |
| The "Connect without encryption?" dialog says its title and message, then the highlighted button, and each button as the highlight moves, through `roAudioGuide` (as the sign-out dialog does) | All | None; not yet heard on a device |
| Lists read each card's `audioGuideText` (title, season and episode, rating, year, runtime) and each profile's name, PIN, and Kids marks | All | None |
| Custom controls say their label when focused, through `roAudioGuide`: setup and sign-in fields, the top bar and avatar menu, the library list, sort, alphabet rail, Search filter and result count, Detail's buttons (Version, Audio, and Subtitles with their values), seasons, and menus, the player's controls with the position, the menu buttons and the menus' rows (with "selected"), Skip Intro, Skip Recap, Skip Credits, Up Next, and the player error's buttons | All | None |
| Setup, sign-in, the profile picker, and PIN say their inline errors as they appear | All | None |
| Full-screen errors and empty states say their title and message, then the focused action, as they appear, at once and again when they repeat (assumption AG-176): the player's error with Retry (Try again for a lost connection), Try Anyway, or Go Back; the shared empty and error state on Home, a library, Search, and Detail, with its Retry or Refresh once it has focus; Detail's episode message; "Server update required" and the other first-run messages, on each show; sign-in's "Can't reach {server}" before Try again | All | Headless only (`tests/views/audioGuide.spec.bs`) |
| The spinner says "Loading" and the busy capsule its state once it shows ("Playback progress is pending…", "Loading subtitles…", "Stopping…"), after what is being said, at once when it replaces an earlier state; a notice card says its title and message ("Reconnecting… The connection to the server was lost…", a refused track or quality change); neither says anything while the player's error covers it | All | Headless only |
| The menus say Info and Stats with what they show as they open, and a section's header with the first row focus reaches in it ("Picture, Quality, Auto"), so a row is heard under its section | All | Headless only |
| Audio-description tracks are ordinary rows in the Audio picker, ranked with commentary, so they are never chosen automatically | All | None |

Closed for Milestone 3 (the rows with headless evidence only, assumption
AG-176; implemented, device check pending): error titles and messages (player,
Detail, first-run messages, and the shared Retry state), the busy capsule
and notice cards, and the section headers in the menus. Speech carries only what
the screen shows, the server's host included where a message names it,
never a URL, token, PIN, or code. Proposed as accepted first-release gaps:
the scrub position while it moves, Detail's hero title and synopsis, and Up
Next's countdown number. Each cohort is checked with
one pass using a non-default Roku caption style and one pass with Audio Guide
on through setup, sign-in, a PIN profile, Home, a library, Search, Detail,
and playback with Options, Skip Intro, Up Next, and an error screen. Both
change device settings, and the Audio Guide pass needs someone who can hear
the TV.

## 13. Milestones and exit criteria

### Milestone 0 — policy and playback feasibility

- A Roku developer account, a 512 MB device, and a 4K/HDR device are available.
- Password sign-in, profiles, and PIN work against a real Silo server over
  `/api/v2`.
- Capability probe, direct play, HLS transcode, progress, stop, and one replan
  work on both devices.
- Every media request (file, manifest, segments, subtitles) is shown to carry
  the account headers, or a server-side fallback is agreed.
- The subtitle matrix in section 9.7 has a result.
- Someone owns the reviewer test server, and the Roku policy questions in
  section 10.2 have answers.

### Milestone 1 — client foundation

- Build, package, sideload, lint, Static Analysis, and test commands are
  reproducible.
- Manifest, memory monitor, registry, API client, auth refresh, profiles/PIN,
  app state, navigation, error envelopes, and secret-safe logging are
  implemented and tested.
- Design tokens from section 5 are in `components/theme/`.

### Milestone 2 — browse

- Home, Movies, Series, Search, details, seasons, and episodes match section 5
  with bounded pagination and deterministic focus.
- Loading, empty, offline, unauthorized, and partial-row failure states are
  usable.

### Milestone 3 — playback

- The protocol-v3 matrix passes on every target device.
- Quality and track replans, progress/resume, server restart, output changes,
  token refresh during playback, and terminal errors behave predictably.
- Skip markers, next episode, and server preferences match the existing apps.
- Accessibility and captions pass the chosen supported matrix.

### Milestone 4 — beta and public readiness

- Deep links and Direct to Play satisfy Roku requirements.
- Performance, memory, accessibility, privacy, store assets, Static Analysis,
  and App Behavior Analysis gates pass.
- A Roku beta is exercised by real Silo households before public submission.

## 14. Server coordination

Nothing in the server needs to change for sign-in, browse, or playback.
`request_origin` in `GET /api/v2/system/info` (S-20, merged 2026-10-25) is
checked when the server reports it, and a server too old to report it is
accepted with a warning (section 7.1). `X-Silo-Device-Platform` is free
text, and device registration, rate limits, and CORS have no platform
allowlist. The following follow-ups are tracked with the server:

- add `roku` to the v2 migration ledger's consumers, with `silo-roku` as its
  source tree;
- add `roku` to the settings manifest's platform list (advisory only);
- add `roku` to the client-diagnostics contract's platforms and the hosted
  collector's allowlist (section 11.1): silo-server and silo-diagnostics
  changes prepared 2026-10-31, to merge and deploy before a release sends
  reports;
- decide the media and subtitle authentication fallback if section 9.4 or
  9.7 fails on hardware;
- keep a resume point from moving backwards across sessions: a stop for a
  session the server no longer holds (rebuilt from its stored attempt after
  a restart) writes that attempt's last progress with a last-write-wins
  upsert, over a newer session's position (hardware run 8, T2c). Refusing
  such a stop, or writing it only when newer (`SetProgressIfNewer`), would
  close the gap the client cannot (a stop whose request timed out but that
  still reaches the server after a newer session's progress);
- consider a media credential that lasts as long as the plan: today the
  access token in the content's headers is the only one on the configured
  origin, so a title that outlasts it needs a reload (section 9.4). A
  session-scoped media token for `HttpHeaders` (valid only for that
  session's media, until its plan expires or it stops) keeps credentials out
  of URLs; accepting `st` itself, as proxy path tokens are, would also work
  but puts a bearer credential in every segment URL;
- keep an original's proxy node on an intent replan: a `track_change` that
  only changes a client-rendered subtitle re-resolves the route, and with
  two or more eligible proxies the round-robin pick can name another node
  although the file, recipe, and audio are the same. Hardware run 23 found
  8 of 11 such switches reloading on a server routed through proxies
  (assumption AG-213). The Roku client now keeps its content on the old
  node instead (section 9.7, assumption AG-218), which relies on the old
  node serving its URL until the token expires or the session stops; with
  the node kept, that deviation can go;
- offer clients that cannot draw ASS a text-only subtitle rendition: a
  sidecar of an ASS track's dialogue as SRT or WebVTT, or an ASS sidecar
  without its drawing and typesetting-only events, named in the plan
  (protocol section 4.2 keeps the client from composing the URL). Today a
  `render` decision serves the track as extracted, at any size, and the
  client downloads and converts typesetting it then drops; hardware run 23's
  built-in English ASS was 10,736,314 bytes (10.24 MiB). The server's
  sidecar route already converts ASS to WebVTT with FFmpeg when asked for
  `.vtt`; what that conversion keeps of drawings and signs is FFmpeg's and
  was not checked (assumption AG-216).

## 15. Open decisions

| Decision | Initial leaning | Needed evidence |
| --- | --- | --- |
| Public Store or beta-first | Beta-first | Roku policy answers and household testing |
| Plain LAN HTTP | Allow after the "Connect without encryption?" confirmation | Roku reviewer answer |
| Password-less (OAuth-only) servers | Explain and stop; no browser sign-in | None; confirm product copy |
| Device-code sign-in | Leads sign-in in every build, as on tvOS (owner, 2026-10-29; section 7.2) | Roku's ruling on criterion 2.2 at submission: Roku allows rendezvous linking only in TVE apps |
| Reviewer test server | Required; owner not yet assigned | An owner and a host |
| Media authentication | `HttpHeaders` on the `ContentNode` | Milestone 0 header test |
| Side-loaded subtitles | Advertised (`sidecar_text`); each sidecar is downloaded and shown as a local SRT track (section 9.7) | Section 12.5 matrix on the cohorts other than the Roku TV |
| PIN prompt on deep link | Prompt for the remembered profile's PIN | Roku answer |
| AC-3/E-AC-3 passthrough | Disabled until proven | Codec/output-change hardware tests |
| Dolby Vision and advanced HDR | Claimed where the probe and display report them (section 9.2) | Dolby Vision on AV1 (profile 10); HDR10+ on a display that reports it |
| Features after the first release | Section 3.3's planned list (D-8) | The order of the planned items, and a choice on each undecided one |
| Roku Search feed | Not planned | Roku guidance if usage grows |
| SiloControl receiver | Built behind bs_const `silocontrol` and `handoff`, on in every build since 2026-10-25; see [`silocontrol.md`](silocontrol.md) section 13 | Spikes C0-1 to C0-7, hardware tests HC-1 to HC-6, and Roku's confirmation |
| Watch Party | Specified at tvOS parity over Roku OS 16's `roWebSocket`, on in every build (D-10); see [`watch-party.md`](watch-party.md) section 13 | Spike W0-1 (the socket's subprotocol and pings) before any other work, then W0-2 to W0-4 |

## 16. Definition of done for this draft

This draft is ready to become an implementation plan when Milestone 0 has an
owner, target devices, a Roku developer account, an owner for the reviewer
test server, and results for the media-authentication and subtitle tests.
