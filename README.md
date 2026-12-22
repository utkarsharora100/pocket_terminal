# Moss Mayhem v1

A native LVGL graphical environment for Raspberry Pi Zero 2 W with a 250×122
Waveshare 2.13-inch V4 monochrome e-paper panel and GT1151 touch controller.
It runs on Raspberry Pi OS. It is not a replacement Linux kernel.

## Build and run on the Pi

For an existing Moss installation, exit the UI first, then run:

```sh
cd ~/moss-mayhem
git pull --ff-only origin moss-mayhem-v1
./setup.sh
```

For a fresh clone:

```sh
git clone --branch moss-mayhem-v1 --recurse-submodules https://github.com/utkarsharora100/pocket_terminal.git moss-mayhem
cd moss-mayhem
./setup.sh
```

The installer checks installed packages, provisions missing components, builds
the handwriting recognizer and LVGL app, selects Chromium, and runs a real
local browser test before launch. It asks for sudo only for system packages.
`./setup.sh --no-launch` prepares without opening the UI. Subsequent launches
use `./moss_mayhem`. A shared package manifest in `tools/runtime-packages.txt`
will also support the future flashable image. The installer does not flash or
upgrade your OS, enable SPI/I2C, change saved network profiles, or configure an
audio device. On fresh Pi OS, enable the hardware interfaces first; if NetworkManager
is not managing Wi-Fi, migrate from the old manager only with local access.
An unsupported/outdated Raspberry Pi OS repository can prevent installation.
The C GPIO library is checked by compiling and linking a small program. If
lgpio is not installed, setup builds a pinned upstream C-only static archive
in `.deps/lgpio`. There is no dependency on the `liblgpio-dev` apt package,
no system library installation, and no additional runtime daemon. This still
requires the kernel to support the GPIO character-device interface.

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
- **Music:** mpv plays local audio and authorized direct streams. Spotify and
  YouTube Music open their real websites using local Chromium, with native
  Open, Search, Library and Sign in controls. No developer credentials are
  needed in the default UI. Existing locally saved track references remain
  available through App actions → Older saves. Protected offline downloads
  are not implemented.
- **AI Chat:** conversation history, OpenAI-compatible LM Studio model API,
  asynchronous network requests, configurable endpoint and model. Start LM
  Studio's server with LAN access and use the PC's IP, e.g. a URL ending in
  `:1234/v1`. Set an optional token in encrypted PC setup, or set both `MOSS_LM_URL` and
  `MOSS_LM_TOKEN` as environment variables. Responses
  are displayed when complete; token streaming is not yet implemented.
- **Notes:** touch ink capture, offline Tesseract OCR or online LM Studio vision
  transcription, review/edit recognized content before saving, typed notes and
  saved note list. Tesseract is not a specialized handwriting model; accuracy
  for cursive and unconstrained handwriting is not established.
- **Browser:** Page mode is the default, displaying actual local browser pixels
  at the native 250×78 viewport below the toolbar. Optional Text mode preserves
  the text/image reader; Reader mode executes JavaScript and applies Mozilla
  Readability. Page mode forwards taps, scrolling, typing,
  Enter, back, forward and reload. No PC required. Chromium keeps its private
  profile across restarts. Media pages remain open beyond the normal three-minute
  idle timeout; use Mode → View to redraw without reloading and Close to stop.
- **Terminal:** persistent real PTY shell with command input and Ctrl-C.
  Text output is simplified; full-screen ANSI/curses applications are not
  supported by this renderer.
- **Settings:** Wi-Fi, Bluetooth, account sign-in, appearance, AI connection,
  browser selection and diagnostics. **Find PC** explicitly probes the local
  private IPv4 subnet for compatible servers on port 1234 without credentials.
  Select a detected URL; the manual LM Studio URL remains available.
- **Weather:** search a city, select the matching location, read current
  temperature, conditions, humidity, wind and the next two days via Open-Meteo.
  The selected city is stored locally; Refresh retrieves current data.
- **Calendar / Tasks / Email:** official Google Calendar, Google Tasks and
  Gmail websites, using the shared local Chromium account session. Sync and
  editing are performed by Google, not a separate custom API client.
- **Alarms:** up to 12 local daily alarms, persistent times and a looping
  original audible chime. Alarms ring only while Moss is running. Dismiss
  stops the chime; Remove deletes a scheduled alarm.
- **News:** BBC RSS headlines by world, technology and business, with original
  links selectable on the e-paper panel.

Choose **More** on the launcher for the second page. All six new icons are
original vector paths converted into monochrome LVGL assets.

The status bar has a clock, network indicator, menu, active-app name and
original moss sprite changing state on activity. Actual Patrick Hand glyphs
and original vector-derived artwork are built into the executable.

## Local setup (no PC needed except LM Studio)

Open **Settings → Diagnostics** to see the dependencies detected on the Pi.
The setup command installs the prerequisites before the UI starts. It does not
accept service terms or sign into third-party accounts on your behalf.

### Configure from the PC

On first launch Moss opens the setup screen automatically and starts the
temporary website. The installer also prints its actual LAN URL and pairing
code. If the Pi is offline, use Wi-Fi then Retry; Skip closes setup and
remembers your choice. Choose Finish setup on the website to complete onboarding.
Afterwards, use Settings → PC setup → Start. Open the displayed LAN address
(port 8080) in your computer browser and enter the visible pairing code.
Basic LAN setup is HTTP; use it only on a trusted private network. It refuses
tokens, API keys and account passwords. The setup portal expires after ten
minutes or five failed pairing attempts, and closes when you select Finish setup.
A paired browser opens the overview directly. Enter the displayed code in a
new browser to replace the previous session without restarting Moss.
Use the navigation to save individual sections before finishing.

The account cards open Spotify, YouTube Music, Gmail, Calendar or Tasks on the
Pi's own browser. In SSH tunnel setup choose **Sign in from PC** and open
the noVNC desktop. Use normal Chromium controls, including popup windows
and the keyboard. Enter the temporary VNC password and sign in to the
provider normally. Starting remote login grants 30 minutes for the desktop and
at least 35 minutes for the paired portal. Choose Done to return control to Moss.
No account cookies are copied from the PC, and no separate PC backend is
needed. Provider login (including popup, CAPTCHA and passkey requirements)
and browser playback remain subject to provider and browser support.

LM Studio needs its LAN server address and a loaded model. Only if server
authentication is enabled does it need a token. Open-Meteo weather, BBC RSS,
local music and local utilities do not need personal API keys. Optional
developer features are separated into YouTube Data API public metadata,
Spotify Soloist receiver and Spotify Web API OAuth/access-token setup.
None is required for normal browser sign-in.

For PC account login or optional secret credentials, use encrypted setup. Run the following in
Windows PowerShell (substitute your Pi username/address if different):

```sh
ssh -L 127.0.0.1:8444:127.0.0.1:8444 -L 127.0.0.1:6080:127.0.0.1:6080 utkarsh@192.168.10.48
```

In that SSH session:

```sh
cd ~/moss-mayhem
python3 services/main.py setup-web tunnel
```

Keep SSH open, visit http://127.0.0.1:8444 and enter the new code. Remote account login additionally uses the forwarded noVNC port 6080. No
certificate exception is needed. Alternatively run
`python3 services/main.py setup-web secure` for HTTPS on port 8443.
Verify the displayed certificate fingerprint before accepting the self-signed
certificate. Do not disable certificate checking. To return to ordinary LAN
setup use `python3 services/main.py setup-web restart`.

Blank credential fields preserve stored values; Clear removes the selected
credential. Test AI connection does not save settings; re-enter new secrets
before saving in encrypted setup. The portal and LVGL share the same private
configuration store. Restart Moss to apply appearance preferences.
See [portal architecture and computer testing](docs/setup-portal.md).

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
The setup command includes on-device recognition and algebra dependencies.
It compiles the external, GPLv3 Seshat recognizer in the Moss state directory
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

Chromium is preferred and installed automatically by `setup.sh`. Existing
WPE installations remain optional; Cog versions below 0.12 are not supported
for automation. Choose Chromium for persistent account sessions.

Chromium runs normally on a private 1024×768 Xvfb desktop with Openbox,
without headless mode, DevTools or WebDriver. Text mode is a separate
lightweight HTTP article reader with no account session. The e-paper Page
mode uses real X11 screenshots and user-directed clicks/keys. Remote
authentication uses temporary x11vnc/noVNC over SSH, not automation.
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
screenshot. Chromium retains the full 1024×768 desktop for all websites. The e-paper
Page mode crops native pixels to 250×78 and pans with Up/Down and Left/Right.
Mode → Fit toggles a scaled whole-desktop overview. Touch coordinates follow
the crop or scaling. This avoids forcing desktop services into a 200×200 website viewport. Music → provider → Web opens
the real website; playback still depends on browser codecs, DRM, account and
site support. It does not bypass playback restrictions.
Use **Browser → Mode** to explicitly select Text or Page.
Enter domains such as `google.com` without typing a scheme. The browser adds
HTTPS, including known canonical www aliases, and preserves explicit HTTP URLs
and subdomains. While typing, tap the suggested address above the keyboard to
complete it. Suggestions use common domains and the 32 most recently visited
origins stored locally in `browser-history.txt`; paths and query strings are
not stored and typing is never sent to a remote suggestion service.
Search directly from URL, or tap a website field and use Type to edit it.
Use the App actions menu for Enter, reload, forward and horizontal scrolling.
Text mode has a selectable link list. The graphical browser does not inspect
the DOM or automatically detect focused fields.
Switching engines closes the old session; browser credentials are not shared
with your PC. The local bridge uses a private generated token and loopback
network binding, not a public browser automation port.

Mozilla Readability 0.6.0 is vendored unmodified from
https://github.com/mozilla/readability/tree/0.6.0 under Apache-2.0
(see `services/vendor/LICENSE.md`). The engine is not bundled.

### Account-based streaming and Google apps

From Music → App actions, choose Spotify or YouTube. **Sign in** opens the
provider's own account page, **Search** opens its website search results, and
**Library** opens the account's web library. Gmail, Calendar and Tasks share
the same Chromium profile in the private Moss state directory. Moss never asks
for developer keys in these screens. Use the service's own sign-out option to
remove an account. No credentials are transmitted to a separate PC.

Spotify protected content may require the OS-supported Widevine package.
Google may reject sign-in from a controlled browser; Moss does not circumvent
that restriction. Both live account flows, audio/DRM compatibility and
performance on the 512 MB Pi must be validated on-device. A single browser page
is used: navigating away from a media site may end playback. This is not a
native background streaming service or an offline-download implementation.
The old Soloist, YouTube Data API and IFrame helpers remain for compatibility
through their service commands, but are not required by the default GUI.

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
