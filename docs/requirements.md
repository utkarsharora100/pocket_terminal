# Moss Mayhem — product requirements

Target: Raspberry Pi Zero 2 W, 250 x 122 monochrome Waveshare V4 touch e-paper,
Raspberry Pi OS/Linux and native LVGL 9.3.0. This branch is a graphical shell,
not the original terminal application.

## Required capabilities

| ID | Requirement | Acceptance criteria |
| --- | --- | --- |
| R01 | Responsive UI | Touch, navigation and service requests remain responsive during panel refresh; no driver waits or blocking I/O on the LVGL event loop. Measure input latency, panel completion time, CPU usage and ghosting on hardware. |
| R02 | Handwritten, 2D game-like visual identity | Original monochrome nature-themed art, legible handwriting-style labels and carefully designed pixel-scale widgets. Preserve a clear monospace font for code, numbers and terminal output. |
| R03 | Gadget manager | List and inspect Wi-Fi, Bluetooth, USB, I2C and SPI devices; offer supported pairing, connection and configuration actions. Distinguish unavailable, detected, connecting and connected states. |
| R04 | Detail and consistency | Shared spacing, typography, focus states, icons, menus, touch targets, error states, empty states and navigation behavior. Inspired by the attention to detail of macOS, not a copy of its interface. |
| R05 | AI chat | Connect to an authenticated LM Studio API on the user's PC, select a model, send prompts, stream responses into a paginated reader, preserve conversations and recover from disconnects. |
| R06 | Music | Library browsing, queue, play/pause, skip, seek, volume and output selection, with original nature-inspired monochrome themes. Integrate Spotify and YouTube Music through permitted official APIs or a compatible companion player; save favorites/playlists and legitimately owned/downloadable music. Playback and UI remain independent. Provider-protected offline audio requires an officially supported offline feature. |
| R07 | Status bar | Persistent compact top bar with current application, contextual menu, connection indicators, time and character. Show battery only when a real supported battery telemetry source exists. |
| R08 | Settings and navigation | Consistent back/home behavior, settings for connectivity, display, typography, theme, audio, AI server and system information, with persisted configuration. |
| R09 | Character | Original small 2D mascot with context-specific expressions or short animation states for apps, settings, errors and activity. Schedule screen changes around e-paper refresh limits. |
| R10 | Terminal application | Restore PTY functionality as an optional isolated mini app, with Bash, libvterm-based parsing, cursor movement, scrollback, terminal resize and special keys. No shell is launched merely by starting the GUI. |
| R11 | Lightweight browser | HTTP(S) reader with headings, readable paginated paragraphs, hyperlinks, monochrome/downsampled images and address/history controls. Initial release need not reproduce arbitrary JavaScript-heavy sites. |
| R12 | Handwriting notes | Capture pen/finger strokes, allow undo and correction, recognize handwriting and save editable text plus original stroke data locally. Defer recognition or provide an explicit unavailable state if the configured recognizer is offline. |
| R13 | Context-sensitive status menu | Each active mini app registers its own menu items and actions with the shell, rather than creating independent copies of the status bar. |

## Design system

Use a 22–24 pixel status area and preserve the remaining space for content.
Prefer one full-screen app at a time, paginated lists, strong monochrome
contrast and generous touch targets. Keep secondary information behind a
deliberate tap. The status bar can open a contextual action menu without
needing a permanently visible desktop-style menu strip.

Typography: a licensed handwritten font should be evaluated at the physical
panel's native resolution; use a larger clear typeface or bitmap font for
dense body text when required. Do not substitute decorative script for
terminal text. Keep the art original. Use an original little forest sprite / moss creature for the mascot. Evaluate a licensed handwriting font such as Patrick Hand at native panel resolution. All interface art and icons must originate as vector graphics or LVGL drawing primitives, never image generation.

Themes: forest, rain, mountain and night are candidate art directions for
the music player. Black, white, texture and negative space create variety
without assuming a color display. Avoid endless animated backgrounds.

## Proposed architecture

- drivers/: existing low-level hardware drivers.
- middleware/: independent display-refresh worker, touch input, monotonic timer.
- core/: application registry, event queue, navigation, service lifecycle, settings.
- ui/: status bar, contextual menus, shared widgets, typography, themes, mascot.
- apps/: launcher, gadgets, settings, chat, music, terminal, browser, notes.
- services/: connectivity, hardware registry, audio, HTTP, LM Studio, PTY,
  recognition, persistence.
- assets/: original art, licensed fonts, sprite frames and theme resources.
- tests/: host-side logic tests, mock HAL, hardware acceptance tests.

LVGL calls belong on one UI thread. Worker threads or separate services
communicate by bounded event queues and never directly manipulate LVGL widgets.
Use dirty regions, coalesced screen updates and a panel worker. Verify each
refresh mode on the actual panel. The Waveshare specification recommends
a full refresh after five consecutive fast/partial refresh operations;
follow panel-specific guidance and measure the tradeoff.

## Engineering rules

Use KISS, SOLID where appropriate in C, dependency inversion across hardware and service boundaries, explicit ownership, testable modules, and small APIs. Prefer composition over inheritance. Apply patterns only where they remove real complexity. Use native LVGL components and build custom reusable widgets where standard components are insufficient. Preserve usability, accessibility, user control and recovery as acceptance criteria, not decorative polish.

See [the research and DFS specification](architecture-research.md) before implementing.

## Implementation decisions

- Wi-Fi: use the operating system's network manager API, not raw shell output
  parsing where a structured interface is available.
- Bluetooth: use BlueZ's D-Bus interface for discovered and paired devices.
- USB: enumerate known devices and handle hotplug events using udev/sysfs.
- I2C and SPI: enumerate configured devices, buses and known drivers via
  sysfs and device-tree information. SPI is not generally auto-discoverable.
  Do not indiscriminately probe live I2C or SPI devices. Only allow explicitly
  supported, device-specific operations.
- AI: use LM Studio's authenticated HTTP API; configure the host, port,
  model and credentials in settings. Keep secrets out of Git; restrict
  network access to the user's trusted LAN. Stream text internally and
  update the e-paper in batches rather than token by token.
- Music: use a separate audio service, with output route and source chosen
  after user confirmation. Persist queue and settings.
- Terminal: use an isolated, on-demand PTY session and a terminal emulator
  model; the core shell must not depend on PTY functionality.
- Browser: use an HTTP client, a lightweight HTML parser and an image
  decoding/dithering path. Enforce content and image size limits, verified
  HTTPS, timeouts and cancellation; do not treat page content as commands.
- Notes: preserve original stroke data and recognized text. The recognizer
  placement and engine are pending user preference and hardware tests.

## Ordered milestones

1. Correct touch polling/state handling and make e-paper updates asynchronous.
   Add timing instrumentation and regression tests.
2. Build the shared UI shell: status bar, application registry, navigation,
   theme system and original mascot states.
3. Implement settings and the device/gadget manager.
4. Add AI chat and the on-demand terminal.
5. Add music and its nature themes; integrate selected audio output.
6. Implement the reader browser and handwriting notes.
7. Complete on-device testing, deployment, performance tuning and recovery UX.

## Open choices

- Mascot: original forest sprite / moss creature, vector artwork.
- Music: Spotify and YouTube Music connections, permitted saved library and local files; output and provider playback capabilities still need verification.
- Handwriting: both offline Pi and online PC recognition; model selection remains open.
- Actual Raspberry Pi OS installation, network manager, audio configuration,
  power telemetry source, and physical touch/refresh benchmark results.

## References

- [Waveshare touch e-paper manual](https://www.waveshare.com/wiki/2.13inch_Touch_e-Paper_HAT_Manual)
- [Waveshare V4 panel specification](https://files.waveshare.com/upload/4/4e/2.13inch_e-Paper_V4_Specification.pdf)
- [LM Studio LAN server](https://lmstudio.ai/docs/developer/core/server/serve-on-network)
- [LM Studio OpenAI-compatible API](https://lmstudio.ai/docs/developer/openai-compat)
- [Linux SPI device model](https://github.com/torvalds/linux/blob/master/Documentation/spi/spi-summary.rst)
- [i2cdetect warnings](https://linux.die.net/man/8/i2cdetect)

This document is a proposed implementation plan, not a claim that the
requirements are already implemented.
