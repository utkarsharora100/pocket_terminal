"""Bounded HTTPS HTTP adapter for the temporary setup session."""
import ipaddress
import ssl
import threading
from http.cookies import SimpleCookie, CookieError
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs

import ai
import common
import configuration
from . import forms, views, onboarding


class SetupServer(ThreadingHTTPServer):
    allow_reuse_address = True
    daemon_threads = True
    timeout = .5

    def __init__(self, target, port, context, session):
        super().__init__((target.address, port), Handler)
        self.context, self.session, self.target = context, session, target
        self.slots = threading.BoundedSemaphore(4)
        port = self.server_address[1]
        self.origin = f"https://{target.address}:{port}"
        self.hosts = {f"{target.address}:{port}"}
        if target.hostname:
            self.hosts.add(f"{target.hostname}:{port}")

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
            request.settimeout(5)
            with self.context.wrap_socket(request, server_side=True) as secure:
                super().process_request_thread(secure, address)
        except (OSError, ssl.SSLError):
            request.close()
        finally:
            self.slots.release()

    def handle_error(self, request, address):
        # No request payloads or credential-bearing tracebacks in logs.
        pass


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def reply(self, status, body=b"", content_type="text/html; charset=utf-8", headers=()):
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header("Content-Security-Policy", "default-src 'none'; style-src 'self'; form-action 'self'; frame-ancestors 'none'; base-uri 'none'")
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
            return cookie["MossSetup"].value if "MossSetup" in cookie else ""
        except CookieError:
            return ""

    def reject(self, status=403):
        self.reply(status, views.result("Request rejected", "Open the setup address shown on Moss and pair again."))

    def do_GET(self):
        if not self.valid_host() or self.server.session.done:
            return self.reject()
        if self.path == "/static/setup.css":
            return self.reply(200, views.CSS, "text/css; charset=utf-8")
        authorized = self.server.session.authorized(self.cookie())
        if self.path == "/":
            if authorized:
                return self.redirect("/settings")
            return self.reply(200, views.pairing())
        if self.path == "/settings" and authorized:
            return self.reply(200, views.settings(self.server.session.csrf))
        return self.reject(404)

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
        if not self.valid_host() or self.headers.get("Origin") != "https://" + self.headers.get("Host", "") or session.done:
            return self.reject()
        try:
            form = self.read_form()
        except (ValueError, UnicodeError, OSError):
            return self.reject(400)
        if self.path == "/pair":
            token = session.pair(form.get("code", ""))
            if token:
                return self.redirect("/settings", (("Set-Cookie", f"MossSetup={token}; Path=/; Secure; HttpOnly; SameSite=Strict"),))
            return self.reply(403, views.pairing("Invalid code or already paired. Restart setup on Moss if needed."))
        csrf = form.get("csrf", "")
        if not session.authorized(self.cookie(), csrf):
            return self.reject()
        if self.path not in ("/check", "/save"):
            return self.reject(404)
        changes = {}
        try:
            changes, replacements = forms.decode(form)
            if self.path == "/check":
                settings, secrets = configuration.preview(changes, replacements)
                try:
                    models = ai.models_at(settings["endpoint"], ai.token_at(settings["endpoint"], secrets.get("lm_token")))
                    message = "LM Studio reachable. " + ("Models: " + ", ".join(models[:8]) if models else "No loaded models.")
                    error = False
                except (OSError, ValueError, KeyError, TypeError):
                    message, error = "Could not connect to LM Studio. Check its server, URL and token.", True
                return self.reply(200, views.settings(csrf, changes, message+" Re-enter any new credentials before saving.", error))
            if not session.claim_save(self.cookie(), csrf):
                return self.reject()
            success = False
            try:
                configuration.update(changes, replacements)
                success = True
                try:
                    onboarding.complete()
                except OSError:
                    pass  # Saved configuration remains valid; first-run prompt may reappear.
                try:
                    common.write_json("setup-web-result.json", {"message":"Settings saved. Restart Moss to apply all preferences."})
                except OSError:
                    pass  # Configuration itself has already been committed.
                self.reply(200, views.result("Settings saved", "Setup is closing. Restart Moss to apply all preferences."))
            finally:
                session.release_save(success)
        except ValueError as exc:
            self.reply(400, views.settings(csrf, changes, str(exc)+" Re-enter any new credentials.", True))
        except OSError:
            self.reply(500, views.settings(csrf, changes, "Could not write configuration. Check Pi storage.", True))
