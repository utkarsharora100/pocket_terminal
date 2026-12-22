# Local setup portal

The Raspberry Pi owns the configuration, browser sessions, services and user
data. A computer on the same private LAN needs only an ordinary web browser.
The browser does not execute Moss services; it submits configuration to Moss.

## Structure

- `services/setup_web.py`: stable entry point used by the LVGL Settings app.
- `services/setup_portal/lifecycle.py`: one temporary server per device user.
- `network.py`: chooses an active private Wi-Fi or Ethernet address, without
  changing network settings. An existing Avahi service makes the hostname
  available as a second URL.
- `tls.py`, `session.py`, `server.py`: reusable per-LAN-address certificate, short-lived pairing state,
  HTTP routing, request validation and connection limits.
- `forms.py`, `views.py`, `templates/`, `static/`: presentation and input
  mapping, independent of service implementations.
- `services/configuration.py`: shared validation and atomic settings writes
  for the device UI and the portal. Secrets are not returned by the normal
  settings reader; both live in a private, mode-0600 settings file. Legacy
  key files are imported on first write and known migrated keys removed.
- `services/ai.py`: model discovery and chat; the portal's explicit Test AI
  connection does not save settings or submit chat prompts.

The first-run screen and installer share the same temporary server. Completing
setup or choosing Skip records onboarding completion. Retry restarts setup
with the current LAN address; the portal remains available from Settings.

The default listener binds only to a private IPv4 LAN interface on HTTP
port 8080, lasts ten minutes, and requires a pairing code, form nonce and
session CSRF token. An already paired browser redirects to the overview;
entering the current code in a new browser rotates the session cookie and
CSRF token. HTTP LAN, SSH and HTTPS use distinct cookie names; stale cookies
are expired and new session tokens expire with the pairing window. The pairing
code itself is never written to a browser cookie. Setup is a top-level,
first-party website; no third-party cookies or assets are required. An old
same-origin pairing form can submit the current code. If the origin is
missing or opaque, the current nonce is required and stale forms redirect
to the new pairing page. A successful pairing whose cookie is not returned
shows a cookie-specific diagnostic instead of repeatedly asking for the code.
Save each settings section separately, then choose Finish setup
to complete onboarding and close the listener. It permits ordinary preferences and fixed account-opening
requests only; credential fields are absent and rejected server-side. HTTP
is not encrypted: use only a trusted LAN. Authenticated AI connection tests
require encrypted setup. No account password crosses the portal.

`providers.py` queues only allowlisted provider URLs; the LVGL loop consumes
requests atomically and launches the Pi's browser. The PC does not store or
transfer account sessions. In SSH tunnel setup, remote_login.py starts
a temporary x11vnc/noVNC connection to the same private graphical Chromium
display. Xvfb and Openbox run normal Chromium without headless mode, DevTools
or WebDriver. The VNC and websockify listeners bind only to loopback; SSH
forwards ports 8444 and 6080. A random temporary VNC password is stored in a
private runtime directory and removed on shutdown. The setup portal never
receives provider passwords, input events or screenshots. The Pi's e-paper
browser is locked while the human controls the desktop. Done closes the
VNC transport and leaves Chromium running; the transport also expires after
30 minutes or when setup closes. Starting remote login extends the authenticated
SSH setup session and its cookie to at least 35 minutes, while the original
pairing code still expires after ten minutes. Provider browser version, codecs, DRM
and device support are not guaranteed.

Encrypted setup is available explicitly on HTTPS port 8443 with a Secure
session cookie, or on SSH-forwarded loopback port 8444. The HTTPS certificate
is reused per IP/hostname and remains self-signed; verify the fingerprint.
SSH protects the local HTTP tunnel without requiring a browser certificate.
All transports reject unexpected Host/Origin headers and cross-site form
submissions. No plaintext listener accepting sensitive credentials is exposed
on Wi-Fi or Ethernet.

## Reproduce the portal test on a computer

On Linux or Windows with WSL, use Python 3.9+ and OpenSSL:

```sh
git clone --branch moss-mayhem-v1 https://github.com/utkarsharora100/pocket_terminal.git
cd pocket_terminal
python3 -m unittest discover -s tests -p 'test_setup_web.py' -v
```

The test uses an isolated temporary state directory, real loopback HTTPS,
and a local HTTP model listing test endpoint. It does not run any production
PC backend or require a Pi, LVGL, browser engine or provider credentials.
Run these checks on a Pi as well. Full system tests remain `make test`.

## Reference implementations

- [RaspAP](https://github.com/RaspAP/raspap-webgui): Pi-hosted admin UI.
- [DietPi Dashboard](https://github.com/ravenclaw900/DietPi-Dashboard):
  device-local dashboard, browser access by IP/hostname.
- [OctoPi](https://github.com/guysoft/OctoPi): appliance-style browser access
  and hostname discovery.
- [balena WiFi Connect](https://github.com/balena-os/wifi-connect):
  on-device Wi-Fi setup portal. Moss does not switch to access-point mode
  because this portal is intended for an already connected LAN.
