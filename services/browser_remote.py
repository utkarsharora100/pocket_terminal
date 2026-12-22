"""Exclusive, time-limited human VNC access to the normal Chromium desktop."""
import hmac
import time

from desktop_remote import DesktopRemote
from setup_portal.providers import ACCOUNTS

from setup_portal.session import REMOTE_LOGIN_SECONDS

LEASE_SECONDS = REMOTE_LOGIN_SECONDS


class RemoteControl:
    def __init__(self, browser):
        self.browser = browser
        self.owner = ""
        self.deadline = 0.0
        self.transport = None

    def expire(self):
        if self.owner and time.monotonic() >= self.deadline:
            print("Remote desktop lease expired.",flush=True)
            self.release()

    def release(self):
        if self.transport:
            self.transport.close()
        self.transport = None
        self.owner = ""
        self.deadline = 0.0
        self.browser.offset = 0
        self.browser.pan_x = 0
        self.browser.page_geometry = None

    def execute(self, request):
        self.expire()
        owner, action = request.get("owner", ""), request.get("action")
        if not isinstance(owner, str) or not 24 <= len(owner) <= 128:
            raise ValueError("Invalid remote session.")
        if self.owner and not hmac.compare_digest(self.owner, owner):
            raise RuntimeError("Another remote login is active.")
        if action == "remote_open":
            provider = request.get("value")
            if provider not in ACCOUNTS or self.browser.args.engine != "chromium":
                raise ValueError("Remote login requires graphical Chromium.")
            self.release()
            engine = self.browser.ensure_engine()
            if not getattr(engine, "graphical", False):
                raise RuntimeError("Restart Moss to use graphical Chromium.")
            try:
                self.owner = owner
                engine.navigate(ACCOUNTS[provider].url)
                self.transport = DesktopRemote(engine)
                self.deadline = time.monotonic() + LEASE_SECONDS
                print("Remote desktop ready (30 minute lease).",flush=True)
                self.browser.keep_alive = True
            except Exception:
                self.release()
                raise
            return {"ready": True}
        if not self.owner:
            raise ValueError("Remote login is closed. Open an account again.")
        if action == "remote_end":
            self.release()
            return {"ready": False}
        if action == "remote_info":
            return self.transport.info()
        raise ValueError("Unknown remote action.")
