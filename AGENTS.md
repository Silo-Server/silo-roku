# Silo Roku

Keep changes scoped to the task. This SceneGraph and BrightScript client
executes server playback plans. Authentication, catalog policy and playback
decisions belong to Silo Server. Update [the spec](docs/spec.md) when scope,
wire behavior, minimum OS or certification plans change.

## Product boundaries

- The first release is sign-in, profiles, browse, search, and playback of
  movies and episodic TV. Section 3 of `docs/spec.md` lists what is deferred;
  do not add deferred features without updating it.
- Ebooks, offline downloads, server administration, and library management
  are not part of the first release. Watch Party is in it, on Roku OS 16 or
  later; `docs/watch-party.md` is its specification.
- TV channels (the guide, and playing a channel the server's administrator
  configured) are in scope; `docs/spec.md` section 5.12 describes them.
  Recordings (DVR), tuner, playlist or guide setup on the device, any field
  that takes a stream address, and `.strm` or other remote-stream shortcuts
  are permanent Silo non-goals. Do not add them here or expose them through a
  Roku-only path.
- Use the native `/api/v2` API. Never fall back to retired v1 routes or jellycompat.
- Match the existing Silo TV apps (tvOS and Android TV) in layout, navigation,
  focus, and player behavior, using the design reference in `docs/spec.md`.
  Record every Roku-specific deviation, with its reason, in that document.

## Cross-client parity

For behavior users notice, check Apple, Android, Roku and Web. Record gaps
[in the PR](README.md#cross-client-parity).
For bug fixes, proceed without asking to open an issue. Link an existing
report when relevant. Apply submission rules to the pull request author.
Before proposing a feature, check [Contributing](README.md#contributing).
Use the [PR template](.github/PULL_REQUEST_TEMPLATE.md) for authorized submissions.

## Architecture rules

- Keep one `roSGScreen` and one root `Scene`; model screens as child components.
- Keep rendering, focus, and navigation on the SceneGraph render thread.
- Perform HTTP and JSON work in `Task` nodes and communicate through observed
  fields. Never block the render thread.
- Centralize API requests, token refresh, profile headers, error decoding, and
  URL resolution. Feature components must not implement their own auth retry.
- Treat playback protocol v3 plans and their URLs as authoritative. Do not
  invent stream URLs, transcode recipes, quality ladders, track ordinals, plan
  IDs, or attempted-plan keys in the client.
- Probe the actual Roku and connected display. Advertise conservative playback
  capabilities and never infer support from model names alone.
- Send account credentials only to the configured Silo server's origin, never
  to a proxy or other origin named in a playback plan.
- Never log access tokens, refresh tokens, profile tokens, device-login codes,
  signed stream URLs, credentials, or server responses that contain them.

## Development workflow

- `docs/development.md` is the procedure for building, sideloading,
  the debug console, and remote control (`npm run roku`). Device address,
  password, and relay come from the gitignored `.env`; see `.env.example`.
- Run `npm run lint` before committing. After `npm run sideload`, confirm the
  change on the device with `npm run roku -- screenshot` or the console; the
  sideload script's success means installed and active, not visually correct.

## Repository hygiene

- Do not commit packaged channels, signing keys, developer-device credentials,
  registry dumps, local server addresses, media fixtures, or tool state.
- Use repository-relative paths in committed documentation.
- Keep third-party code and generated artifacts out of the repository unless
  their license and update process are documented.
- Test on real low-memory and 4K/HDR Roku hardware before claiming support;
  simulators and sideloading alone are not release evidence.
