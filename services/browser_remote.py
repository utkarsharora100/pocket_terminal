"""Short-lived exclusive control of the actual browser, never a second profile."""
import base64
import hmac
import time
from urllib.parse import urlsplit

from browser_geometry import viewport_for_url
from setup_portal.providers import ACCOUNTS

WIDTH, HEIGHT = 720, 540
IDLE_SECONDS = 90
KEYS = {"Tab", "Enter", "Escape", "Backspace", "ArrowUp", "ArrowDown"}


class RemoteControl:
    def __init__(self, browser):
        self.browser = browser
        self.owner = ""
        self.deadline = 0.0

    def expire(self):
        if self.owner and time.monotonic() >= self.deadline:
            self.release()

    def release(self):
        self.owner = ""
        self.deadline = 0.0
        b = self.browser
        if b.engine:
            try:
                b.viewport = viewport_for_url(b.engine.current_url())
                b.engine.set_viewport(*b.viewport)
                b.offset = 0
                b.page_geometry = None
            except Exception:
                b.close()

    def execute(self, request):
        self.expire()
        owner, action = request.get("owner", ""), request.get("action")
        if not isinstance(owner, str) or len(owner) < 24 or len(owner) > 128:
            raise ValueError("Invalid remote session.")
        if self.owner and not hmac.compare_digest(self.owner, owner):
            raise RuntimeError("Another login window is active. Close it or wait for it to expire.")
        b = self.browser
        if action == "remote_open":
            provider = request.get("value")
            if provider not in ACCOUNTS or b.args.engine != "chromium":
                raise ValueError("Remote account login requires Chromium and a supported service.")
            try:
                e = b.ensure_engine()
                # Claim before entering the site, so the Pi cannot capture input.
                self.owner = owner
                self.deadline = time.monotonic() + IDLE_SECONDS
                e.set_viewport(WIDTH, HEIGHT)
                e.navigate(ACCOUNTS[provider].url)
                b.keep_alive = True
            except Exception:
                self.release()
                raise
            return {"ready": True}
        if not self.owner:
            raise ValueError("Remote login is closed. Open an account again.")
        self.deadline = time.monotonic() + IDLE_SECONDS
        e = b.engine
        value = request.get("value", "")
        if action == "remote_end":
            self.release()
            return {"ready": False}
        if action == "remote_click":
            x, y = map(float, value.split(","))
            if not (0 <= x < 1 and 0 <= y < 1):
                raise ValueError("Click outside browser.")
            e.click(x, y)
        elif action == "remote_text":
            if urlsplit(e.current_url()).scheme != "https":
                raise ValueError("Account text input requires an HTTPS provider page.")
            if not isinstance(value, str) or len(value) > 2000:
                raise ValueError("Input is too long.")
            e.type(value)
        elif action == "remote_key":
            if value not in KEYS:
                raise ValueError("Unsupported key.")
            e.key(value)
        elif action == "remote_scroll":
            amount = int(value)
            if abs(amount) > 1000:
                raise ValueError("Scroll out of range.")
            e.scroll(amount)
        elif action == "remote_back":
            e.back()
        elif action == "remote_reload":
            e.reload()
        elif action != "remote_frame":
            raise ValueError("Unknown remote action.")
        # Raw full-colour pixels, never the e-paper framebuffer or cached file.
        frame = e.screenshot()
        if not frame or len(frame) > 1_400_000:
            raise RuntimeError("Browser frame unavailable.")
        location = urlsplit(e.current_url())
        # Display just the actual origin, never query strings or auth codes.
        origin = location.scheme + "://" + (location.hostname or "") if location.scheme in ("http", "https") else ""
        if location.port:
            origin += ":" + str(location.port)
        return {"image": base64.b64encode(frame).decode("ascii"), "focus": e.focus(), "origin": origin}
