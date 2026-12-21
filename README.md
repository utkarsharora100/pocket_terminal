# Moss Mayhem v1

A native LVGL graphical environment for Raspberry Pi Zero 2 W with a 250×122
Waveshare 2.13-inch V4 monochrome e-paper panel and GT1151 touch controller.
It runs on Raspberry Pi OS. It is not a replacement Linux kernel.

## Build and run on the Pi

Enable SPI and I2C in `sudo raspi-config`. Install packages (package names
can differ by Raspberry Pi OS release):

```sh
sudo apt update
sudo apt install -y git build-essential liblgpio-dev python3 python3-pil ffmpeg tesseract-ocr bluez network-manager
git clone --branch moss-mayhem-v1 --recurse-submodules https://github.com/utkarsharora100/pocket_terminal.git moss-mayhem
cd moss-mayhem
make -j2
./moss_mayhem
```

Run as a normal user with access to GPIO, SPI, I2C, network and audio devices.
Do not run as root just to make the terminal work. If access fails, configure
appropriate device groups/udev permissions and log in again. NetworkManager
is needed for Wi-Fi management; BlueZ is needed for Bluetooth. Do not change
the running network manager from an SSH session without an alternate connection.
Run from the repository directory, or set `MOSS_SERVICE` to the absolute
path of `services/main.py`. Ctrl-C/SIGTERM closes the worker, shell and player.

## Apps

- **Gadgets:** Wi-Fi and Bluetooth discovery, selectable results and connection
  commands; USB, I2C and SPI inventory from Linux sysfs and device nodes.
  Generic bus scanning does not probe addresses or write arbitrary registers.
  Bluetooth connection requires pairing via BlueZ where required by the device.
- **Music:** local library, file/authorized direct stream playback via ffplay,
  pause, stop, selectable files, three illustrated nature themes and saving
  permitted direct audio files. The app menu includes Spotify Connect controls.
  The Spotify Web API controls an existing authorized playback device; it does
  not itself decode Spotify audio on the Pi. YouTube Music's official browser
  player is not embedded in this native shell. No unofficial stream extraction
  or protected offline downloads.
- **AI Chat:** conversation history, OpenAI-compatible LM Studio model API,
  asynchronous network requests, configurable endpoint and model. Start LM
  Studio's server with LAN access and use the PC's IP, e.g. a URL ending in
  `:1234/v1`. Set `MOSS_LM_TOKEN` if authentication is required. Responses
  are displayed when complete; token streaming is not yet implemented.
- **Notes:** touch ink capture, offline Tesseract OCR or online LM Studio vision
  transcription, review/edit recognized content before saving, typed notes and
  saved note list. Tesseract is not a specialized handwriting model; accuracy
  for cursive and unconstrained handwriting is not established.
- **Browser:** lightweight HTTP(S) text reader with first accessible image,
  scrollable text and linked URLs. No JavaScript execution, cookies or full
  desktop HTML rendering.
- **Terminal:** persistent real PTY shell with command input and Ctrl-C.
  Text output is simplified; full-screen ANSI/curses applications are not
  supported by this renderer.
- **Settings:** LM Studio endpoint/model, OCR preference and nature theme
  persistence. Local and online ink recognition remain explicit choices.

The status bar has a clock, network indicator, menu, active-app name and
original moss sprite changing state on activity. Actual Patrick Hand glyphs
and original vector-derived artwork are built into the executable.

## Spotify authorization

Create a Spotify developer app and register a supported redirect URI, e.g.
`http://127.0.0.1:8765/callback`. Set the same URI in the authorization command:

```sh
python3 services/spotify_auth.py YOUR_CLIENT_ID http://127.0.0.1:8765/callback
```

Open the printed URL on the PC and approve the requested scopes. Copy the
complete browser redirect address into the command prompt, including its query
parameters (the loopback page itself need not load). The PKCE flow checks state
and stores tokens privately, refreshing them when expired. Alternatively,
set the short-lived `MOSS_SPOTIFY_TOKEN` environment variable. Spotify playback
requires Premium and an available Spotify Connect playback device. No credentials
are committed.

## Architecture

- `src/driver/`: hardware interfaces. `src/middleware/`: LVGL HAL, touch and
  coalescing display worker with bounded BUSY waits and shutdown.
- `src/core/`: async subprocess transport and persistent shell/audio lifecycle.
- `src/ui/`: native shared shell, navigation, keyboard, status and components.
- `src/apps/`: app registry and independent view/controllers.
- `services/`: bounded, modular Python service adapters, standard library HTTP,
  persistence and optional Pillow imaging.
- `src/assets/`: compiled original vector-derived artwork and OFL font.

Only the LVGL thread creates and modifies LVGL objects. Rendering produces a
logical 250×122 framebuffer, coalesced by the e-paper worker. Physical refresh
speed is limited by the panel; the application avoids continuous animation.
The full refresh interval is conservative and must be measured on hardware.

State is stored in `~/.local/share/moss-mayhem`; override with `MOSS_STATE`.
Audio files default to `~/Music`; override with `MOSS_MUSIC`. Stored notes and
chat histories are local plain text; protect device access. Online OCR sends the
ink to the configured model only after explicit selection.

## Verification

`make test` checks real LVGL rendering/navigation, service subprocess transport,
real PTY output, HTTP parsing/image handling, settings and note persistence, and
the authorized audio download path against a local test HTTP endpoint. The
application itself has no simulated hardware mode and no fake service responses.
The Pi display, touch, Bluetooth and audio still require physical hardware
testing. Third-party accounts and the PC's LM Studio service require user
configuration; live provider authentication/playback was not tested here.
