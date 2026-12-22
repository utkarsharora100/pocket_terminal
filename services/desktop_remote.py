"""Temporary loopback-only noVNC transport for a user-controlled X display."""
import pathlib
import secrets
import socket
import string
import time

from graphical_browser import stop_process

VNC_PORT, WEB_PORT = 5900, 6080
WEB_ROOT = pathlib.Path("/usr/share/novnc")


def is_listening(port):
    with socket.socket() as sock:
        sock.settimeout(.3)
        return sock.connect_ex(("127.0.0.1", port)) == 0


class DesktopRemote:
    def __init__(self, desktop):
        self.desktop = desktop
        self.vnc = self.web = None
        self.password = ""
        self.password_file = desktop.directory / "vnc-password"
        if not (WEB_ROOT / "vnc.html").is_file():
            raise RuntimeError("Install noVNC using Moss setup.")
        if is_listening(VNC_PORT) or is_listening(WEB_PORT):
            raise RuntimeError("Remote desktop port is already in use.")
        self.password = "".join(secrets.choice(string.ascii_letters + string.digits) for _ in range(8))
        try:
            self.password_file.touch(mode=0o600, exist_ok=False)
            self.password_file.write_text(self.password + "\n", encoding="utf-8")
            self.vnc = desktop.spawn([
                "x11vnc", "-display", desktop.display, "-auth", desktop.env["XAUTHORITY"],
                "-localhost", "-listen", "127.0.0.1", "-rfbport", str(VNC_PORT),
                "-passwdfile", str(self.password_file), "-forever", "-noshared"
            ])
            self.wait(self.vnc, VNC_PORT)
            self.web = desktop.spawn([
                "websockify", "--web", str(WEB_ROOT), f"127.0.0.1:{WEB_PORT}",
                f"127.0.0.1:{VNC_PORT}"
            ])
            self.wait(self.web, WEB_PORT)
        except BaseException:
            self.close()
            raise

    @staticmethod
    def wait(process, port):
        deadline = time.monotonic() + 7
        while time.monotonic() < deadline:
            if process.poll() is not None:
                raise RuntimeError("Remote desktop service exited.")
            if is_listening(port):
                return
            time.sleep(.2)
        raise RuntimeError("Remote desktop service did not start.")

    def info(self):
        if self.vnc.poll() is not None or self.web.poll() is not None:
            raise RuntimeError("Remote desktop disconnected.")
        return {"password": self.password, "url": "http://127.0.0.1:6080/vnc.html?autoconnect=true&resize=scale"}

    def close(self):
        stop_process(self.web)
        stop_process(self.vnc)
        self.web = self.vnc = None
        self.password_file.unlink(missing_ok=True)
        self.password = ""
