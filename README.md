# Moss Mayhem v1

A native LVGL graphical environment for Raspberry Pi Zero 2 W with a 250×122
Waveshare 2.13-inch V4 monochrome e-paper panel and GT1151 touch controller.
It runs on Raspberry Pi OS. It is not a replacement Linux kernel.

## Build and run on the Pi

Enable SPI and I2C in `sudo raspi-config`. Install packages (package names
can differ by Raspberry Pi OS release):

```sh
sudo apt update
sudo apt install -y git build-essential liblgpio-dev python3 python3-pil python3-dbus python3-venv mpv tesseract-ocr bluez network-manager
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
- **Music:** local files and authorized audio streams use mpv with local IPC.
  Spotify Soloist is the recommended local receiver; its documented controls
  play music via the Pi's audio hardware. YouTube uses a visible official
  IFrame player on the same Pi, with local LVGL controls; a graphical display
  of at least 200×200 is mandatory. No stream extraction or protected downloads.
  Search by song or artist, select Play, and save local track references.
  Nature artwork, local library and permitted direct audio downloads remain.
- **AI Chat:** conversation history, OpenAI-compatible LM Studio model API,
  asynchronous network requests, configurable endpoint and model. Start LM
  Studio's server with LAN access and use the PC's IP, e.g. a URL ending in
  `:1234/v1`. Set `MOSS_LM_TOKEN` if authentication is required. Responses
  are displayed when complete; token streaming is not yet implemented.
- **Notes:** touch ink capture, offline Tesseract OCR or online LM Studio vision
  transcription, review/edit recognized content before saving, typed notes and
  saved note list. Tesseract is not a specialized handwriting model; accuracy
  for cursive and unconstrained handwriting is not established.
- **Browser:** Page mode is the default, displaying actual local browser pixels
  at the native 250×78 viewport below the toolbar. Optional Text mode preserves
  the text/image reader; Reader mode executes JavaScript and applies Mozilla
  Readability. Page mode forwards taps, scrolling, typing,
  Enter, back, forward and reload. No PC required. The browser engine runs
  on demand and closes after three minutes of inactivity.
- **Terminal:** persistent real PTY shell with command input and Ctrl-C.
  Text output is simplified; full-screen ANSI/curses applications are not
  supported by this renderer.
- **Settings:** standalone setup pages for browser engine/start/status, Spotify
  key/start/status, YouTube local player, LM Studio connection/model, appearance,
  OCR and local dependency diagnostics.

The status bar has a clock, network indicator, menu, active-app name and
original moss sprite changing state on activity. Actual Patrick Hand glyphs
and original vector-derived artwork are built into the executable.

## Local setup (no PC needed except LM Studio)

Open **Settings → Diagnostics** to see the dependencies detected on the Pi.
The software does not silently install system packages or accept service
terms on your behalf. Use the setup screens after installing the required
components.

### Wi-Fi and Bluetooth

From Settings (or Gadgets), choose Wi-Fi or Bluetooth. Wi-Fi offers scan,
saved connections, radio on/off, hidden open/WPA2/WPA3 networks, join,
disconnect, auto-join, forget, details, and DHCP/static IPv4 and DNS settings.
IPv4 edits change the saved profile; reconnect to apply them. NetworkManager
must manage the Wi-Fi interface, and permissions must allow profile changes.
New profiles use its D-Bus AddConnection API so passwords are not passed in
process arguments. Enterprise and WEP configuration are not supported in the
new-network wizard; activate a preconfigured profile from Saved.

Bluetooth uses BlueZ: scan, paired devices, power, two-minute discoverability,
pairable mode, connect, disconnect, trust/untrust, device info, and remove.
The Pair button supports Just Works devices; PIN/passkey confirmation and
keyboard entry require an interactive BlueZ agent outside Moss at present.
No pairing credentials are automatically confirmed.

### Handwritten math

The **Math** mini-app records actual touch strokes instead of only pixels.
Install its optional on-device recognition and algebra dependencies:

```sh
sh tools/install_math.sh
```

This compiles the external, GPLv3 Seshat recognizer in the Moss state directory
and runs its sample expression. It requires Boost and Xerces-C, plus SymPy
for symbolic calculations. No PC, cloud API, or internet is needed after
installation. Compilation can take a while on a Pi Zero 2 W. The installer automatically applies
the [upstream C++11 compatibility patch](https://github.com/falvaro/seshat/pull/20)
by danipozo against the pinned Seshat revision, then performs a clean build.
If a previous installation failed on GCC 10 with ambiguous Boost tuple or
minmax or distance calls, rerun the updated installer; it reuses that checkout.
The installer also upgrades an existing first-generation compatibility patch.

Draw one expression at a time, tap **Read**, correct the recognized equation
in the editable field, and tap OK. **New** clears the canvas; **Undo** removes
the last stroke. **Edit** accepts typed expressions or a corrected recognition.

Supported solver examples: `2(3+4)`, `1/2+sqrt(9)`, `2x+1=5`,
`x^2-5x+6=0`, `diff(x^3,x)`, `integrate(x^2,x,0,1)`,
and `limit(sin(x)/x,x,0)`. Fraction, square-root, power, integral,
derivative, and limit notation have a conversion path from LaTeX.
Results use exact symbolic values where supported, plus a decimal approximation
for real non-integer numbers. The equation solver works over the reals, for one
unknown. Recognition is not infallible; always review the transcription.
Arbitrary prose word problems and general step-by-step derivations are not implemented.

### JavaScript browser

WPE WebKit is the preferred low-resource engine. On Raspberry Pi OS releases
providing the following packages:

```sh
sudo apt install cog wpewebkit-driver python3-selenium python3-pil
```

Cog 0.12 or later is required for stable WebDriver automation. Older
Cog versions (such as Bullseye's 0.8.1) cannot start this renderer.
If your distribution lacks compatible Cog or headless support, install Chromium.
Choose the package provided by your OS:

```sh
sudo apt install chromium-browser python3-websocket python3-pil
# Debian instead of Raspberry Pi OS, if chromium-browser is unavailable:
# sudo apt install chromium python3-websocket python3-pil
python3 services/main.py browser-setup engine chromium
python3 services/main.py browser-setup start
```

Chromium uses the local DevTools Protocol via websocket-client, with no
Playwright download required. Existing Playwright installations remain supported.
The system Chromium is used directly. Do not disable the
browser sandbox or run Moss as root. In **Settings → Browser**, select Auto,
WPE or Chromium, then Start to test the actual renderer. Status displays the
local bridge and dependency state. Bridge launches and engine changes are
serialized; a listening or busy bridge is reused rather than launching a second
process. Stop the bridge explicitly with `python3 services/main.py browser-setup stop`.
If another process occupies port 9877, inspect it with `ss -ltnp 'sport = :9877'`
and stop only the old Moss process. If startup fails, the last log line is
shown on screen. Inspect the complete log with
`tail -n 40 ~/.local/share/moss-mayhem/browser.log` (or under MOSS_STATE). The local browser starts it automatically
on the first request. Page mode is selected by default. The real site is drawn
directly on the body without a text summary, link list, image border or stretched
screenshot. The normal browser viewport is 320×240 CSS pixels; YouTube, YouTube Music
and Spotify use a 200×200 CSS-pixel viewport. The real screenshot is scaled
proportionally to the 250×78 display area, converted to black and white, and
panned with Up/Down. Mode → Fit toggles a whole-viewport overview. Touch
coordinates follow the scaling and pan offset. Music → provider → Web opens
the real website; playback still depends on browser codecs, DRM, account and
site support. It does not replace the supported visible player or Spotify Connect.
Use **Browser → Mode** to explicitly select Text, Reader or Page.
Enter domains such as `google.com` without typing a scheme. The browser adds
HTTPS, including known canonical www aliases, and preserves explicit HTTP URLs
and subdomains. While typing, tap the suggested address above the keyboard to
complete it. Suggestions use common domains and the 32 most recently visited
origins stored locally in `browser-history.txt`; paths and query strings are
not stored and typing is never sent to a remote suggestion service.
Search directly from URL, or tap a website search field to open the keyboard
and submit it. Tap other input fields to edit them; Type also edits a focused
field. Use the App actions
menu for Enter, reload, forward and horizontal scrolling. Reader mode has a selectable link list.
Switching engines closes the old session; browser credentials are not shared
with your PC. The local bridge uses a private generated token and loopback
network binding, not a public browser automation port.

Mozilla Readability 0.6.0 is vendored unmodified from
https://github.com/mozilla/readability/tree/0.6.0 under Apache-2.0
(see `services/vendor/LICENSE.md`). The engine is not bundled.

### Spotify — local playback

Download Spotify Soloist for the Pi's architecture from the official
[download page](https://developer.spotify.com/personal/documentation/soloist/reference/downloads-and-updates).
It is not redistributed in this repository. ARM64 releases are primarily
tested on Trixie; Bookworm compatibility must be checked according to the
current download documentation. Install with the executable on PATH (or set
`MOSS_SOLOIST` to its path), and configure PipeWire/PulseAudio and an audio output.

In the Spotify Developer dashboard generate your personal Soloist API key
(Premium required for setup). On the Pi choose **Settings → Spotify → API Key**,
paste it, then Start. The key is passed over private stdin to the official
setup command, not through the command-line argument list. Pair Moss Mayhem
from Spotify on your phone once. In Music → Menu → App actions select Spotify.
For catalog search, authorize a Spotify Web API application once using the
existing PKCE helper on the Pi: `python3 services/spotify_auth.py CLIENT_ID REDIRECT_URI`.
Open its authorization URL on a phone or the Pi browser. The Web API access
token is separate from the Soloist API key; the helper stores and refreshes it
locally. Use Search for song/artist matches and Play on a result. Save stores
a local reference in Saved, not an offline audio file.
The audio is decoded and output on the Pi. Soloist's documented control socket
is bound to 127.0.0.1:9090; adjust with MOSS_SOLOIST_PORT if needed. Command
controls and status require a reachable, paired Soloist installation.
Official builds expire after 90 days and must be downloaded again. Check
`soloist.log` in the state directory for startup errors.

### YouTube — supported visible player

The official YouTube IFrame player needs at least 200×200 visible pixels.
A 250×122 e-paper panel cannot accommodate it. Connect a suitable local
HDMI/display and launch Moss in a local graphical session (Wayland/X11).
Install Chromium and choose **Settings → YouTube → Open**. This opens
an actual official YouTube player on the Pi, with its normal controls and
ads. Enable YouTube Data API v3 in Google Cloud, create a restricted API key,
and enter it under Settings → YouTube → API Key. Select YouTube in Music →
App actions and use Search to browse embeddable music videos and Play to
control the visible player. Save stores the video reference in Saved. The local page reports state and rejects
control while hidden or unavailable. It does not provide the full YouTube
Music Premium library or offline catalog. No PC, unofficial extraction,
background hidden player or audio separation is used. Without the extra display, search and saving references work, but playback
is unavailable. Neither provider exposes a supported audio download API.
For an authorized direct audio-file URL, select Local → App actions → Download.

### Native local browser test

Run on a device with the actual engine installed, from the repo root:

```sh
python3 tests/browser_live.py --engine chromium --executable /usr/bin/chromium
# or:
python3 tests/browser_live.py --engine wpe
```

This runs JavaScript in the engine, extracts the resulting DOM with Readability
and verifies a PNG screenshot; no mock browser is used.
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
Only a changed completed frame queues a refresh. Updates settle for 100 ms
(up to 300 ms during continuous input), and the worker waits at least 200 ms
after a physical update before starting another. The text cursor does not blink.
The panel sequence follows the original Pocket Terminal: the first changed frame
and every 100th changed frame thereafter use a full base-image refresh followed
by a partial refresh; other changed frames use the partial waveform and write
only the current image to RAM 0x24. Each update waits for BUSY to clear, then
puts the panel to sleep. Identical frames are skipped, and the asynchronous
worker still coalesces LVGL dirty regions. The 100-frame interval reproduces
the original project's setting; it is not a manufacturer-endorsed limit.
If ghosting increases, use a shorter interval (build with
`-DEPD_FULL_REFRESH_INTERVAL=10`). Physical timing and ghosting must be checked
on the actual HAT.

State is stored in `~/.local/share/moss-mayhem`; override with `MOSS_STATE`.
Audio files default to `~/Music`; override with `MOSS_MUSIC`. Stored notes and
chat histories are local plain text; protect device access. Online OCR sends the
ink to the configured model only after explicit selection.

## Verification

`make test` checks real LVGL rendering/navigation, service subprocess transport,
real PTY output, HTTP parsing/image handling, settings and note persistence, and
the authorized audio download path against a local test HTTP endpoint, bridge
authentication/lifecycle and the visible-display requirement. The
application itself has no simulated hardware mode and no fake service responses.
The Pi display, touch, Bluetooth and audio still require physical hardware
testing. Third-party accounts and the PC's LM Studio service require user
configuration; live provider authentication/playback and ARM browser engine
compatibility require on-device testing.
