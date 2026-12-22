"""Bounded HTTP adapter with explicit basic-LAN, TLS and SSH transports."""
import ipaddress
import ssl
import socket
import sys
import threading
from http.cookies import SimpleCookie, CookieError
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs

import ai
import common
import configuration
from . import forms, views, onboarding, providers, network, remote_login


class SetupServer(ThreadingHTTPServer):
    allow_reuse_address = True
    daemon_threads = True
    timeout = .5

    def __init__(self, target, port, context, session, transport=None):
        self.transport = transport or ("https" if context is not None else "tunnel")
        if self.transport == "lan":
            if context is not None or not any(target.subnet.subnet_of(n) and ipaddress.ip_address(target.address) in target.subnet for n in network.PRIVATE):
                raise ValueError("Basic setup must bind to a private LAN.")
        elif self.transport == "tunnel":
            if context is not None or target.address != "127.0.0.1" or not target.subnet.subnet_of(ipaddress.ip_network("127.0.0.0/8")):
                raise ValueError("SSH tunnel setup must bind only to IPv4 loopback.")
        elif self.transport != "https" or context is None:
            raise ValueError("Invalid setup transport.")
        self.sensitive = self.transport != "lan"
        self.remote_owner = ""
        # Cookies are scoped to hosts, not ports. Keep HTTP separate from
        # previous HTTPS sessions, which plaintext cannot overwrite.
        self.cookie_name = {"lan":"MossSetupLAN", "tunnel":"MossSetupTunnel",
                            "https":"__Host-MossSetupTLS"}[self.transport]
        super().__init__((target.address, port), Handler)
        self.context, self.session, self.target = context, session, target
        self.slots = threading.BoundedSemaphore(8)
        port = self.server_address[1]
        self.scheme = "https" if context is not None else "http"
        self.origin = f"{self.scheme}://{target.address}:{port}"
        self.hosts = {f"{target.address}:{port}"}
        if target.hostname:
            self.hosts.add(f"{target.hostname}:{port}")

    def close_remote(self):
        owner, self.remote_owner = self.remote_owner, ""
        if owner:
            try:
                remote_login.execute(owner,"remote_end")
            except (RuntimeError, ValueError, OSError):
                pass  # Independent lease also expires in the browser bridge.

    def server_close(self):
        try:
            self.close_remote()
        finally:
            super().server_close()

    def verify_request(self, request, address):
        return ipaddress.ip_address(address[0]) in self.target.subnet

    def process_request(self, request, address):
        if not self.slots.acquire(blocking=False):
            self.shutdown_request(request)
            return
        try:
            super().process_request(request, address)
        except Exception:
            self.slots.release()
            raise

    def process_request_thread(self, request, address):
        try:
            if self.context is None:
                request.settimeout(15)
                super().process_request_thread(request, address)
                return
            request.settimeout(5)
            # A browser given a bare IP may try HTTP first. Redirect only;
            # never serve pairing or accept settings over plaintext.
            first = request.recv(1, socket.MSG_PEEK)
            if first and first in b"GHPOD":
                try:
                    PlainRedirect(request, address, self)
                finally:
                    self.shutdown_request(request)
                return
            with self.context.wrap_socket(request, server_side=True) as secure:
                secure.settimeout(15)
                super().process_request_thread(secure, address)
        except (OSError, ssl.SSLError):
            request.close()
        finally:
            self.slots.release()

    def handle_error(self, request, address):
        # No request payloads or credential-bearing tracebacks in logs.
        pass


class PlainRedirect(BaseHTTPRequestHandler):
    """No forms or session cookies over HTTP."""
    def log_message(self, *args):
        pass

    def do_GET(self):
        self.send_response(303)
        self.send_header("Location", self.server.origin + "/")
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Length", "0")
        self.end_headers()

    do_HEAD = do_GET

    def do_POST(self):
        self.send_error(400, "Use the HTTPS setup address on Moss.")


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def reply(self, status, body=b"", content_type="text/html; charset=utf-8", headers=()):
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("Referrer-Policy", "same-origin")
        self.send_header("Content-Security-Policy", "default-src 'none'; style-src 'self'; img-src 'self'; form-action 'self'; frame-ancestors 'none'; base-uri 'none'")
        self.send_header("X-Content-Type-Options", "nosniff")
        for key, value in headers:
            self.send_header(key, value)
        self.end_headers()
        try:
            self.wfile.write(body)
        except OSError:
            pass

    def redirect(self, target, headers=()):
        self.reply(303, headers=(("Location", target), *headers))

    def valid_host(self):
        return self.headers.get("Host", "").lower() in self.server.hosts

    def cookie(self):
        try:
            cookie = SimpleCookie(self.headers.get("Cookie", ""))
            return cookie[self.server.cookie_name].value if self.server.cookie_name in cookie else ""
        except CookieError:
            return ""

    def cookie_header(self, token=""):
        secure = "; Secure" if self.server.context is not None else ""
        age = self.server.session.remaining_seconds() if token else 0
        # Lax permits a top-level navigation from another site while still
        # excluding cross-site POSTs and subresources. Origin and CSRF checks
        # protect all state-changing requests independently.
        return ("Set-Cookie", f"{self.server.cookie_name}={token}; Path=/; HttpOnly; SameSite=Lax; Max-Age={age}{secure}")

    def pairing_reply(self, status=200, message=""):
        # Clear only the transport's session cookie, not provider cookies.
        return self.reply(status, views.pairing(self.server.session.pair_nonce, message),
                          headers=(self.cookie_header(),))

    def reject(self, status=403, message="Open the setup address shown on Moss and pair again."):
        self.reply(status, views.result("Setup request rejected", message),
                   headers=(self.cookie_header(),) if status == 410 else ())

    def pairing_event(self, event):
        # Log only fixed event names, never codes, tokens, or request fields.
        print("Setup pairing: " + event, file=sys.stderr, flush=True)

    def same_origin(self):
        expected = self.server.scheme + "://" + self.headers.get("Host", "").lower()
        return self.headers.get("Origin", "").lower() == expected

    def validate_post_origin(self):
        # Explicit foreign origins are never accepted. Opaque or missing
        # origins are handled by the required per-session form tokens below.
        expected = self.server.scheme + "://" + self.headers.get("Host", "").lower()
        origin = self.headers.get("Origin")
        if origin not in (None, "null") and origin.lower() != expected:
            return False
        return self.headers.get("Sec-Fetch-Site") not in ("cross-site", "same-site")


    def do_GET(self):
        if not self.valid_host():
            return self.reject(message="Use the exact IP address or hostname shown on Moss.")
        if self.server.session.done:
            return self.reject(410, "Setup expired. Restart the website on Moss.")

        if self.path == "/static/setup.css":
            return self.reply(200, views.CSS, "text/css; charset=utf-8")
        if self.path == "/static/forest.svg":
            return self.reply(200, views.ART, "image/svg+xml")
        authorized = self.server.session.authorized(self.cookie())
        if self.path == "/remote":
            if self.server.transport != "tunnel":
                return self.reject(message="Remote sign-in requires SSH tunnel setup.")
            if not authorized:
                return self.redirect("/", (self.cookie_header(),))
            csrf=self.server.session.csrf
            if not self.server.session.claim_save(self.cookie(),csrf):
                return self.redirect("/settings/accounts")
            try:
                return self.reply(200,views.remote_page(csrf,remote_login.execute(csrf,"remote_info")))
            except (RuntimeError,ValueError,OSError,KeyError):
                return self.redirect("/settings/accounts")
            finally:
                self.server.session.release_save(False)
        if self.path == "/":
            if authorized:
                return self.redirect("/settings")
            return self.pairing_reply(message="Pairing window ended. Restart setup to pair a new browser." if self.server.session.pairing_expired else "")
        confirmed = self.path == "/settings?paired=1"
        if self.path == "/settings" or confirmed or self.path.startswith("/settings/"):
            section = "overview" if self.path == "/settings" or confirmed else self.path[len("/settings/"):]
            if section not in views.SECTIONS:
                return self.reject(404, "Unknown settings page.")
            if authorized:
                if confirmed:
                    self.pairing_event("dashboard authenticated")
                return self.reply(200, views.settings(self.server.session.csrf, sensitive=self.server.sensitive, section=section, setup_address=self.server.target.address, remote_available=self.server.transport=="tunnel"))
            if confirmed:
                self.pairing_event("issued session cookie not returned or no longer valid")
                return self.reply(403, views.cookie_required(), headers=(self.cookie_header(),))
            return self.redirect("/", (self.cookie_header(),))
        return self.reject(404, "This page does not exist. Open the setup address shown on Moss.")

    def read_form(self):
        length = int(self.headers.get("Content-Length", "0"))
        if not 0 < length <= 64000 or self.headers.get_content_type() != "application/x-www-form-urlencoded":
            raise ValueError("Invalid request.")
        values = parse_qs(self.rfile.read(length).decode("utf-8"), keep_blank_values=True, max_num_fields=32)
        if any(len(v) != 1 for v in values.values()):
            raise ValueError("Repeated form field.")
        return {k:v[0] for k,v in values.items()}

    def do_POST(self):
        session = self.server.session
        if not self.valid_host():
            return self.reject(message="Use the exact setup address shown on Moss.")
        if session.done:
            return self.reject(410, "Setup expired. Restart the website on Moss.")
        if not self.validate_post_origin():
            if self.path == "/pair":
                self.pairing_event("cross-origin request rejected")
            return self.reject(message="Cross-site request blocked. Open the setup address directly in this browser.")
        try:
            form = self.read_form()
        except (ValueError, UnicodeError, OSError):
            return self.reject(400, "Invalid form. Reload the setup page and try again.")
        if self.path == "/pair":
            if session.authorized(self.cookie()):
                return self.redirect("/settings")
            # A same-origin POST is already protected against cross-site
            # form submission. Permit the current code from an older tab;
            # opaque/missing Origin still requires the current nonce.
            if session.pairing_expired:
                return self.pairing_reply(403,"Pairing window ended. Restart setup to pair a new browser.")
            if not session.valid_pair_nonce(form.get("pair_nonce", "")) and not self.same_origin():
                self.pairing_event("old form without matching origin; new form requested")
                return self.redirect("/", (self.cookie_header(),))
            token = session.pair(form.get("code", "").strip())
            if token:
                self.server.close_remote()
                self.pairing_event("code accepted; session cookie issued")
                return self.redirect("/settings?paired=1", (self.cookie_header(token),))
            if session.pairing_expired:
                message = "Pairing window ended. Restart setup to pair a new browser."
            elif session.saving:
                message = "A save is in progress. Wait a moment and retry."
            elif session.done:
                message = "Too many incorrect attempts. Press Retry on Moss for a new code."
            else:
                message = f"Incorrect pairing code. {5-session.attempts} attempts left."
                self.pairing_event("incorrect code")
            return self.pairing_reply(403, message)
        csrf = form.get("csrf", "")
        if not session.authorized(self.cookie()):
            return self.redirect("/", (self.cookie_header(),))
        if not session.authorized(self.cookie(), csrf):
            return self.redirect("/settings")
        if self.path in ("/remote-open", "/remote-end"):
            if self.server.transport != "tunnel":
                return self.reject(message="Remote account sign-in requires SSH tunnel setup.")
            if not session.claim_save(self.cookie(),csrf):
                return self.reject(message="Another setup operation is running.")
            try:
                if self.path == "/remote-open":
                    provider = form.get("provider","")
                    if provider not in providers.ACCOUNTS:
                        return self.reject(400, "Unknown account.")
                    session.extend_remote()
                    remote_login.execute(csrf,"remote_open",provider)
                    self.server.remote_owner=csrf
                    return self.redirect("/remote",(self.cookie_header(session.cookie),))
                remote_login.execute(csrf,"remote_end")
                self.server.remote_owner=""
                return self.redirect("/settings/accounts")
            except (RuntimeError, ValueError, OSError):
                return self.reply(503,views.settings(csrf,message="Could not open or close the graphical Pi browser. Check browser.log and install the browser components.",error=True,sensitive=True,section="accounts",remote_available=True),headers=(self.cookie_header(session.cookie),))
            finally:
                session.release_save(False)
        if self.path == "/launch":
            try:
                message = providers.request_open(form.get("provider",""))
                return self.reply(200,views.settings(csrf,message=message,sensitive=self.server.sensitive,section="accounts",setup_address=self.server.target.address, remote_available=self.server.transport=="tunnel"))
            except (ValueError,OSError):
                return self.reply(400,views.settings(csrf,message="Could not request that account service.",error=True,sensitive=self.server.sensitive,section="accounts",setup_address=self.server.target.address, remote_available=self.server.transport=="tunnel"))
        if self.path == "/finish":
            if not session.claim_save(self.cookie(), csrf):
                return self.reject()
            success = False
            try:
                onboarding.complete()
                common.write_json("setup-web-result.json", {"message":"Setup complete. Restart Moss to apply all preferences."})
                success = True
                return self.reply(200, views.result("Setup complete", "You can close this tab. Restart Moss to apply all preferences."), headers=(self.cookie_header(),))
            except OSError:
                return self.reply(500, views.settings(csrf, message="Could not finish setup. Check Pi storage.", error=True, sensitive=self.server.sensitive))
            finally:
                session.release_save(success)
        if self.path not in ("/check", "/save"):
            return self.reject(404)
        section = form.get("section", "")
        allowed = {
            "ai": {"endpoint", "model", "lm_token", "clear_lm_token"},
            "device": {"theme", "ocr", "browser_engine"},
            "developer": {"youtube_key", "soloist_key", "spotify_token", "clear_youtube_key", "clear_soloist_key", "clear_spotify_token"},
        }
        if section and (section not in allowed or set(form) - allowed[section] - {"csrf", "section"}):
            return self.reject(400, "Invalid settings section or fields.")
        if self.path == "/check" and section not in ("", "ai"):
            return self.reject(400, "Test connection is only available on the AI page.")
        changes = {}
        try:
            changes, replacements = forms.decode(form)
            if not self.server.sensitive and any(k in form or "clear_"+k in form for k in configuration.KEYS):
                return self.reject(message="Sensitive credentials require encrypted setup. No credentials were saved.")
            if not self.server.sensitive and self.path == "/check" and ai.token_at(changes.get("endpoint",configuration.snapshot()["endpoint"]),configuration.credential("lm_token")):
                return self.reject(message="Testing an authenticated LM Studio endpoint requires encrypted setup.")
            if self.path == "/check":
                settings, secrets = configuration.preview(changes, replacements)
                try:
                    models = ai.models_at(settings["endpoint"], ai.token_at(settings["endpoint"], secrets.get("lm_token")) if self.server.sensitive else None)
                    message = "LM Studio reachable. " + ("Models: " + ", ".join(models[:8]) if models else "No loaded models.")
                    error = False
                except (OSError, ValueError, KeyError, TypeError):
                    message, error = "Could not connect to LM Studio. Check its server, URL and token.", True
                return self.reply(200, views.settings(csrf, changes, message+(" Re-enter any new credentials before saving." if self.server.sensitive else ""), error,sensitive=self.server.sensitive,section="ai"))
            if not session.claim_save(self.cookie(), csrf):
                return self.reject()
            success = False
            try:
                configuration.update(changes, replacements)
                if section:
                    self.reply(200, views.settings(csrf, message="Settings saved.", sensitive=self.server.sensitive, section=section, setup_address=self.server.target.address, remote_available=self.server.transport=="tunnel"))
                    return
                success = True
                try:
                    onboarding.complete()
                except OSError:
                    pass  # Saved configuration remains valid; first-run prompt may reappear.
                try:
                    common.write_json("setup-web-result.json", {"message":"Settings saved. Restart Moss to apply all preferences."})
                except OSError:
                    pass  # Configuration itself has already been committed.
                self.reply(200, views.result("Settings saved", "Setup is closing. Restart Moss to apply all preferences."), headers=(self.cookie_header(),))
            finally:
                session.release_save(success)
        except ValueError as exc:
            self.reply(400, views.settings(csrf, changes, str(exc), True,sensitive=self.server.sensitive,section=section or "overview"))
        except OSError:
            self.reply(500, views.settings(csrf, changes, "Could not write configuration. Check Pi storage.", True,sensitive=self.server.sensitive,section=section or "overview"))
