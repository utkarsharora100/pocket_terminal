# Moss Mayhem: researched architecture and recursive requirements

Status: design and research only. Implementation must proceed in tested increments.
Target: Raspberry Pi Zero 2 W (512 MB RAM, four Cortex-A53 cores), 250 x 122
one-bit e-paper, GT1151 touch, LVGL 9.3.0. The interface should have a handwritten
nature-themed 2D game aesthetic, not resemble a scaled-down conventional desktop.

## 1. Design decision

Choose a native C/LVGL shell on Raspberry Pi OS Lite, not a new kernel, Electron,
a permanent Chromium desktop or an entire web application. Preserve existing
hardware adapters while decoupling them from the GUI. Use system services for
hardware, audio and networking, and a PC companion only for work the Pi cannot
reasonably carry out. Keep the graphical shell useful when the PC is offline.

A native shell avoids a full browser runtime for every app, allows direct
control of dirty regions, and provides a consistent e-paper UX. Browser-like
content should be parsed into native reader widgets. A supported external player
may still be necessary for licensed streaming.

## 2. DFS requirements decomposition

Depth-first scope: for every user requirement, visit the feature's children
(recognize -> act -> feedback -> failure -> recovery -> verify); then visit shared
infrastructure and quality requirements. Leaves are acceptance-test candidates,
not a claim of completeness or implemented functionality. Revisit branches when
hardware testing exposes constraints. Keep the R01-R13 identifiers traceable.

### R01 — Responsive UI
- Input: calibrated coordinate transform, press/hold/release, debounce, edge
  events or bounded polling, multi-input arbitration, USB/Bluetooth keyboard.
  Test no false releases, no duplicate taps, no CPU-spinning poll loop.
- Rendering: LVGL I1 (MSB), byte-aligned invalid regions, conversion tests,
  independently owned buffers, coalesced pending frames, newest-frame policy,
  finite BUSY timeout, partial/full refresh policy and ghosting recovery.
- Concurrency: one UI owner, bounded event queues, cancellation and workers;
  avoid sharing writable strings across UI and service threads.
- Scheduling: batch chat text, audio progress and sprite changes; never repaint
  just because a timer fired. Measure UI input latency separately from panel
  response. Run stress and idle power tests.

### R02 and R04 — visual identity and craft
- Font: licensed handwriting-style titles and menus; test Patrick Hand at
  native size; separate legible body and monospace technical fonts; glyph
  subset, missing glyph policy and font license attribution.
- Visual language: original SVG/vector paths drawn by hand/code, no generative
  imagery, one-bit icon variants, intentional line thickness and spacing.
  Rasterize source SVGs at build time when runtime vector rendering is costly.
- Custom LVGL components: status bar, menu, tile, list row, icon, dialog,
  paginated reader, stroke canvas, sprite and keyboard. Compose widgets first;
  create custom LVGL classes only when custom state/drawing is warranted.
- Consistency: single theme source, spacing tokens, hierarchy, text truncation,
  error and disabled states, focus indicators, zoom/font-size preference.
  Test each element on actual hardware, not only a scaled desktop mockup.

### R03 — gadget manager
- Discover network access points and Bluetooth devices; enumerate connected
  USB and configured I2C/SPI devices. Annotate source and last observation.
- Device record: stable ID, type, display name, status, capabilities, details,
  permission state. Use a registry and backend adapters.
- Wi-Fi: scan and refresh, connect with credentials, disconnect, retry, show
  unavailable/radio off/auth failure; do not display keys in logs.
- Bluetooth: discovery, pairing confirmation, connect/disconnect, trust/forget,
  profile capability, cancellation, pairing failure; no silent pairing.
- USB: hotplug, names/IDs, keyboard/audio/storage capability and safe eject
  where supported. Do not unmount devices being used without warning.
- I2C/SPI: list configured buses and registered/known board devices, identify
  driver ownership and unsupported actions. No arbitrary probing of active
  equipment. SPI is generally board-declared, not automatically discoverable.
- Test refresh during hotplug, permission denial, missing adapter and failures.

### R05 — LAN AI chat
- Host settings: address, port, authentication, model list, test connection,
  clear unavailable status. Keep token outside source control and logs.
- Chat: conversation list, prompt editor, cancel, streaming response,
  pagination, scrollback, copy/save where appropriate, safe Markdown subset.
- Service: shared libcurl transport, request timeout, bounded response size,
  JSON parsing, streaming event parser, cancellation and connection recovery.
- Persistence: save user messages and partial response state without treating
  remote content as a command. Network errors preserve the conversation.
- Test malformed API responses, model unavailable, disconnected PC, long
  output, cancellation and multiple requests without blocking touch.

### R06 — music
- Provider adapters: local library via MPD/libmpdclient; Spotify through
  official OAuth PKCE and Spotify Web API playback control on compatible
  authorized devices; YouTube Music via a provider-supported companion player.
- Music functions: library, search, favorites/playlists, queue, previous/next,
  play/pause, position, volume, repeat/shuffle and available audio output.
- Offline: save user-owned or licensed downloadable files and permitted
  playlist/favorite metadata. Protected provider offline audio must use the
  authorized provider's actual offline feature, not extracted streams.
- Nature themes: forest, rain, mountains and night, vector-designed; independent
  from playback; ensure track title and controls stay readable.
- Provider rules: Spotify streaming requires Premium and supported playback.
  Its browser SDK depends on JS and protected media support; do not assume
  native integration on the Pi. YouTube embeds require at least 200x200 viewport,
  exceeding this panel height. YouTube policies disallow unapproved audio
  extraction/caching/offline playback. Test PC control before promising direct
  playback on the Pi. Account sign-in, refresh, revocation and rate limits.
- Audio route: test Bluetooth and USB separately; handle removed devices,
  reconnection, track unavailable, connection loss, stop/resume.
- Test music continues across app switches where provider allows it.

### R07 and R13 — shared status and menu bar
- Persistent shell owns app title, menu access, time, network state, audio
  indicator and forest sprite. Show battery only from supported telemetry.
- Context actions: registered per active app, common Back/Home/Settings,
  clear enabled/disabled and destructive-action confirmation.
- One tap opens menu, no tiny individual click targets; never encode critical
  status using animation alone. Time updates at minute boundaries only if shown.
- Test state transitions, long app names, connectivity and app switching with
  no stale menu action or misleading status.

### R08 — settings/navigation
- Groups: connectivity, display, theme/type size, audio, AI provider, storage,
  system, accessibility. Include apply/cancel and contextual help.
- Navigation: launcher, back stack, home from every foreground app, modal
  dialogs, keyboard navigation, retain useful state without retaining all views.
- Settings persistence: validate, schema version/migration, transactional writes,
  safe defaults, restore/reset, confirm irreversible changes.
- Test invalid settings, power interruption, first run and return from submenus.

### R09 — forest sprite
- Original hand-designed vector silhouette and pose set; states idle, listening,
  thinking, reading, writing, music, settings, disconnected, error.
- Event-driven transitions; short sparse frame changes only when useful, pause
  while idle or when refresh budget is exhausted. Provide reduced-motion mode.
- Character never obscures content or replaces an accessible text/status indicator.
- Test all state mappings and ensure no perpetual refresh loop.

### R10 — terminal app
- Isolated on-demand PTY session using forkpty and upstream libvterm. Set
  realistic terminal rows/columns and TERM, parse control sequences, track
  cursor, screen, scrollback, UTF-8, resize, keyboard shortcuts and Ctrl keys.
- Own file descriptors and child process; handle fork failure, EOF, partial
  writes, shell exit, signal handling, cancellation and waitpid cleanup.
- Run as normal user, not root; no shell process on GUI launch.
- Test sustained output, ANSI, editor interaction, session exit and restart.

### R11 — reader browser
- HTTP(S): verified TLS, redirects, URL validation, bounded time/size, encoding,
  cancellation, reject unsupported schemes, handle offline/error states.
- Parse HTML with a standards-aware C parser into document blocks (headings,
  text, lists, links, images, alt text). No arbitrary JS execution in v1.
- Paginate to screen width; next/previous/scroll, link navigation, URL entry,
  history, bookmarks, readable type settings, back.
- Decode allowed image formats with maximum compressed+decoded sizes, fit
  to width and dither into monochrome. Do not load every image at once.
- Test broken HTML, oversized/invalid images, malformed URLs, long pages,
  redirects, timeouts, no article text and a disconnected network.

### R12 — handwriting notes
- Capture touch strokes as timestamped normalized coordinates, preserve
  pressure only if controller supports it; stroke segmentation, undo/redo,
  erase, clear confirmation, multi-line/character entry and keyboard correction.
- Store raw vectors plus recognized editable text transactionally; notes list,
  create, rename, search, edit, autosave, export and deletion confirmation.
- Strategy: offline compact recognizer (quantized model after benchmarking),
  online PC recognizer/vision model only if configured and available; select
  capability and connectivity without silently sending private notes.
- Recognition failure: keep strokes, present editable candidates/confidence
  only if supported, permit manual correction, retry later.
- Test capture accuracy independently from OCR, representative handwriting
  benchmark (CER/WER, response latency, peak memory), offline fallback,
  disconnect mid-request and power-loss recovery.

## 3. Non-functional requirements (shared DFS branch)

All numerical values are preliminary engineering targets to measure and adjust
on target hardware, not observed benchmarks.

| Quality | Requirement and test |
| --- | --- |
| Latency | UI event dispatch p95 <= 50 ms while services run; separately record panel partial/full completion latency. Full physical refresh is inherently slower. |
| Memory | Track RSS, LVGL heap and service memory; provisional shell RSS budget 64 MiB before OCR/media services, retain at least 64 MiB system available memory under representative load. Avoid OOM by bounding content and lazy loading. |
| CPU / power | No busy polling; measure idle CPU, current draw, refresh count and playback workload. Stop scans and animations when inactive. Use configured power telemetry only. |
| Rendering | 250x122 pixel geometry, one-bit output, no clipping, deterministic bit ordering, target-specific partial refresh quality, timeout/recovery, no unnecessary panel updates. Follow panel guidance on periodic full refresh. |
| Reliability | No deadlocks, data races, dangling callbacks or unmanaged child processes. Exercise 8-hour mixed-use soak, repeated app lifecycle, service crash and device disconnect. |
| Data durability | Power loss must not corrupt committed notes/configuration. Use SQLite transactions or atomic file replacement for small config; keep recoverable previous version. Test forced restart during save. |
| Security | Least privilege; no root GUI, validate input, HTTPS certificate verification, restricted trusted LAN API access, tokens private, explicit pairing and consent, no credential logs, validate files and media payloads. |
| Privacy | Local-first notes/chat; disclose online recognition; no default telemetry, user controls deletion and export; minimize stored provider data. |
| Availability | Local notes/settings/terminal/reader cache usable when network/PC absent. Each provider exposes available/unavailable/retry state; graceful degradation. |
| Accessibility | High-contrast text, legible fonts, explicit labels, keyboard focus, no status conveyed by animation alone; generous physical tap targets, reduced motion, confirm or undo. |
| Usability | Common task within roughly three deliberate taps from launcher; visible state, meaningful errors and recovery, consistent navigation, user feedback, task completion and error-rate tests. |
| Maintenability | Small typed C APIs, private implementations, documented ownership/error codes, consistent style, unit tests, adapter contract tests, no unnecessary abstractions. |
| Compatibility | Pin LVGL and third-party versions; confirm Raspberry Pi OS architecture, kernel, device paths and installed services; API capability checks and explicit unsupported states. |
| Testing | Host tests with fake adapters, desktop LVGL pixel/snapshot testing, compiler warnings, sanitizers/static analysis, target integration, performance and UX tests. No fake results. |
| Deployability | Reproducible clean clone/build, dependency versions, service startup, logs without secrets, health check, manual rollback to last working commit, no automatic destructive updates. |
| Legal / licensing | Use official authorized music access, review provider scopes/terms, preserve font/asset/dependency licenses and attribution. No protected-stream extraction. |
| Observability | Structured event and service logs, timing counters, display refresh counters, resource stats, bounded log size; conceal sensitive data. |

## 4. API and library decision matrix

| Domain | Recommended | Alternatives and trade-off |
| --- | --- | --- |
| GUI | Native LVGL 9.3 C widgets | EEZ generator adds workflow coupling; browser/desktop engines cost memory and complicate native e-paper rendering. |
| Panel | Current Waveshare/SSD1680 driver behind display adapter, asynchronous worker | A synchronous flush is simple but freezes UI; use bounded handoff and finite recovery. |
| Touch | GT1151 driver, GPIO edge event via supported lgpio/Linux API | Tight polling wastes CPU; bounded polling is a fallback after testing. |
| Wi-Fi | NetworkManager libnm async API | If OS uses a different backend, add explicit adapter rather than shell command parsing. |
| Bluetooth | BlueZ D-Bus Adapter1/Device1 | Avoid parsing bluetoothctl console output; proper agent interaction for pairing. |
| USB | libudev and sysfs | Avoid lsusb string parsing; event subscription supports hotplug. |
| I2C/SPI | Kernel sysfs, board/device-tree registry, approved drivers | Unrestricted bus probing cannot be trusted and can disrupt live devices. |
| HTTP | libcurl multi worker + a C JSON library (cJSON or Jansson) | One shared network service vs repeated ad hoc HTTP clients; pin selected dependencies. |
| AI chat | LM Studio OpenAI-compatible API, authenticated LAN | Local large model on a 512 MB Pi is not the default. |
| Music local | MPD + libmpdclient | GStreamer/mpv are candidates if specialized streams require direct decoding; do not duplicate playback engines unnecessarily. |
| Spotify | Official OAuth PKCE, Web API playback/device/library | Browser SDK only with supported browser/DRM and Premium; test compatible playback endpoint. |
| YouTube Music | Provider-supported playback/companion | No direct audio extraction, unauthorized downloading, background embed, or undersized embedded player. |
| Terminal | forkpty + upstream libvterm | Raw-text PTY output fails terminal semantics; start on-demand. |
| Reader | libcurl + Lexbor native HTML parser, bounded PNG/JPEG decoder | Full browser engine supports more sites but is resource-heavy; v1 is reader, not JS browser. |
| Notes | Vector stroke canvas + SQLite + recognition strategy | Benchmark lightweight quantized offline handwriting recognizer; use authenticated PC recognizer online with consent. |
| Persistence | SQLite local database, protected config/token storage | JSON only for simple versioned config; use transactions for notes, playlists, chat. |
| Artwork | SVG source and LVGL draw primitives; compile small 1-bit sprites | Runtime SVG support is possible; avoid runtime heavy vector engine until resource benchmark. |

## 5. Modular C architecture and API design

Use a single native shell process initially, plus existing OS/audio services.
Do not introduce microservices, RPC, plugin loaders or a dependency injection
framework until there is a real requirement. Add modules incrementally.

```
src/
  drivers/             existing hardware code
  middleware/          display, touch, time, hardware adapters
  core/                 app registry, lifecycle, navigation, event queue, settings
  ui/                   status bar, menu, layout, widgets, fonts, themes, mascot
  apps/
    launcher/
    gadgets/
    settings/
    chat/
    music/
    terminal/
    browser/
    notes/
  services/
    network/
    bluetooth/
    devices/
    http/
    ai/
    audio/
    terminal/
    reader/
    recognition/
    storage/
assets/                 original SVG vector source, licensed fonts, converted assets
tests/                  unit, host integration, hardware, UX
docs/                   product requirements, architecture, API contracts
```

API boundary: modules expose public headers and opaque handles where private state
needs ownership. Each module owns its resources and has explicit initialization,
shutdown and errors. Do not expose every private helper. APIs should communicate
with typed structures, fixed ownership rules and documented thread affinity.
Use explicit capability queries, bounded asynchronous requests, completion
events, cancellation and timeouts. Never access mutable state through an
unprotected shared global. All UI mutation happens on the LVGL owner thread.

Recommended patterns, only where needed:
- Adapter: hardware platforms, network services, external music APIs.
- Registry: apps and supported device capabilities. No dynamic plugins in v1.
- Observer: bounded typed event queue, subscriptions removed on app close.
- Strategy: refresh mode, OCR online/offline, local/remote music provider.
- State machine: app lifecycle, connection/pairing, playback, display worker.
- Command: contextual status-menu actions with enable predicate and callback.
- Facade: small shared app-facing service API over library specifics.
- Composition: LVGL custom components composed from standard widgets first.

KISS and SOLID in C: single responsibility for a module, stable interfaces
rather than oversized structs, replaceable adapters with equivalent contracts,
and dependency inversion through narrow function-table interfaces only at real
boundaries. Prefer ordinary functions and direct calls inside a module.
No generic framework for future features that do not exist. Start with a simple
application registry and a navigation API; add complexity when justified.

## 6. UI/UX aims

Translate usability heuristics into testable rules: visibility of state,
familiar labels, freedom to back out, consistent behavior, prevention of errors,
recognition over memorization, efficient repeated tasks, minimalist design,
recoverable errors, and contextual help. Measure actual task completion time,
mis-taps, backtracking and user confidence through on-device testing.

Keep the header short, use a readable app title and large contextual menu
target, and put the most important action within easy reach. Treat status icons
as indicators unless they are large enough for reliable tapping. Provide a
single app content region and optional paginated views. High contrast and
physical touch target testing matter more than dense desktop-like decoration.
Handwriting-style type and the forest sprite create identity; body text,
technical values, error messages and terminal text remain clear. A user should
not have to wait through an animation or learn hidden gestures.

## 7. Primary documentation reviewed

- [Raspberry Pi Zero hardware](https://www.raspberrypi.com/documentation/computers/zero.html)
- [Waveshare touch panel](https://www.waveshare.com/wiki/2.13inch_Touch_e-Paper_HAT_Manual)
- [Waveshare V4 specification](https://files.waveshare.com/upload/4/4e/2.13inch_e-Paper_V4_Specification.pdf)
- [LVGL 9.3 threading](https://lvgl.io/docs/open/9.3/details/integration/adding-lvgl-to-your-project/threading)
- [LVGL 9.3 events](https://lvgl.io/docs/open/9.3/details/common-widget-features/events.html)
- [LVGL 9.3 widgets](https://lvgl.io/docs/open/9.3/details/common-widget-features/basics.html)
- [LVGL 9.3 SVG](https://lvgl.io/docs/open/9.3/details/libs/svg)
- [LVGL 9.3 canvas](https://lvgl.io/docs/open/9.3/details/widgets/canvas)
- [LVGL font converter](https://lvgl.io/tools/fontconverter/)
- [Patrick Hand license metadata](https://github.com/google/fonts/blob/main/ofl/patrickhand/METADATA.pb)
- [NetworkManager libnm async scanning](https://networkmanager.dev/docs/libnm/latest/NMDeviceWifi.html)
- [BlueZ Adapter API](https://bluez.readthedocs.io/en/latest/adapter-api/)
- [BlueZ Device API](https://bluez.readthedocs.io/en/latest/device-api/)
- [libudev](https://www.freedesktop.org/software/systemd/man/247/libudev.html)
- [Linux GPIO character device API](https://www.kernel.org/doc/html/latest/userspace-api/gpio/chardev.html)
- [Linux SPI support](https://github.com/torvalds/linux/blob/master/Documentation/spi/spi-summary.rst)
- [i2cdetect warnings](https://linux.die.net/man/8/i2cdetect)
- [libcurl multi](https://curl.se/libcurl/c/libcurl-multi.html)
- [LM Studio server on LAN](https://lmstudio.ai/docs/developer/core/server/serve-on-network)
- [LM Studio OpenAI-compatible API](https://lmstudio.ai/docs/developer/openai-compat)
- [MPD protocol](https://mpd.readthedocs.io/en/latest/protocol.html)
- [Spotify PKCE](https://developer.spotify.com/personal/documentation/web-api/concepts/authorization-code-pkce-flow)
- [Spotify playback transfer](https://developer.spotify.com/personal/documentation/web-api/reference/transfer-a-users-playback)
- [Spotify Web Playback SDK](https://developer.spotify.com/personal/documentation/web-playback-sdk)
- [Spotify developer policy](https://developer.spotify.com/personal/documentation/policy)
- [YouTube minimum functionality](https://developers.google.com/youtube/terms/required-minimum-functionality)
- [YouTube developer policies](https://developers.google.com/youtube/terms/developer-policies)
- [YouTube Music offline feature](https://support.google.com/youtubemusic/answer/6313535)
- [Upstream libvterm](https://www.leonerd.org.uk/code/libvterm/)
- [Lexbor HTML parser](https://lexbor.org/modules/html/)
- [SQLite](https://www.sqlite.org/about.html)
- [LiteRT](https://github.com/google-ai-edge/LiteRT) (candidate offline inference runtime, platform/model compatibility not yet benchmarked)
- [NN/g usability heuristics](https://www.nngroup.com/articles/ten-usability-heuristics/)
- [W3C target-size guidance](https://www.w3.org/WAI/WCAG22/Understanding/target-size-minimum) (use as a design reference; CSS pixels are not physical e-paper pixels)

## 8. Development order and exit gates

First complete panel/input infrastructure and measurements (R01); then shared
UI component library, app registry, status/menu, vector identity and navigation
(R02, R04, R07-R09, R13). Implement settings and device manager (R03, R08).
Implement AI and terminal (R05, R10), music providers (R06), then browser and
handwriting (R11, R12). Run integration and hardware/UX acceptance checks
at each milestone; do not declare a feature complete on mocks alone.

Before any provider-specific implementation, confirm installed OS and services,
audio route, official API eligibility/authentication, and Pi/PC connectivity.
Before offline recognizer choice, benchmark accuracy and resource consumption.
