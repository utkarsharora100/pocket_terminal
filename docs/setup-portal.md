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

The setup listener runs on the selected interface for ten minutes at most,
requires a pairing code and a per-session pairing nonce, then uses a Secure
HttpOnly SameSite cookie and a CSRF token. It rejects unexpected Host/Origin
headers, cross-site form submissions and clients outside the selected subnet.
The same-origin referrer policy preserves browser POST origins. Opaque or
missing origins require the same unguessable form tokens; explicit foreign
origins are always rejected. HTTP requests only receive an HTTPS redirect,
never a settings form. It is not a public web server. Check the displayed
certificate fingerprint before entering the pairing code or credentials.
The certificate is reused on the same IP/hostname for up to one year,
so retrying does not produce a different fingerprint. It remains self-signed;
normal browser trust warnings cannot be removed without establishing trust.
The optional SSH transport binds the same handler exclusively to IPv4
loopback port 8444. SSH local port forwarding encrypts the network traffic,
and no plaintext settings listener is exposed on Wi-Fi/Ethernet.
See the README for the commands.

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
