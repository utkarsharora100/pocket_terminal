"""Normal graphical Chromium on a private virtual desktop.

No DevTools, WebDriver, headless flags or changes to browser identity.
X11 input is driven only by explicit user actions from the e-paper UI.
"""
import os
import pathlib
import secrets
import shutil
import signal
import subprocess
import tempfile
import time

from browser_address import normalize_url

WIDTH, HEIGHT = 1024, 768


def stop_process(process, timeout=4):
    if process is None:
        return
    if process.poll() is None:
        process.terminate()
        try:
            process.wait(timeout=timeout)
        except subprocess.TimeoutExpired:
            try:
                os.killpg(process.pid, signal.SIGKILL)
            except ProcessLookupError:
                pass
            process.wait()


class GraphicalChromium:
    graphical = True

    def __init__(self, executable, profile):
        self.xvfb = self.wm = self.browser = None
        self.runtime = tempfile.TemporaryDirectory(prefix="moss-desktop-")
        self.directory = pathlib.Path(self.runtime.name)
        self.env = dict(os.environ)
        self.url = ""
        self.display = None
        stage = "X display selection"
        try:
            self.display = self.choose_display()
            authority = self.directory / "Xauthority"
            authority.touch(mode=0o600)
            self.env.update(DISPLAY=self.display, XAUTHORITY=str(authority))
            stage = "X authentication"
            subprocess.run(["xauth", "-f", str(authority), "add", self.display,
                            "MIT-MAGIC-COOKIE-1", secrets.token_hex(16)],
                           check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=5)
            stage = "Xvfb"
            self.xvfb = self.spawn(["Xvfb", self.display, "-screen", "0",
                                    f"{WIDTH}x{HEIGHT}x24", "-auth", str(authority),
                                    "-nolisten", "tcp", "-noreset"])
            self.wait_for(lambda: self.run("xdotool", "getdisplaygeometry"), self.xvfb, 8)
            stage = "Openbox and Chromium"
            self.wm = self.spawn(["openbox"])
            executable = executable or shutil.which("chromium") or shutil.which("chromium-browser")
            if not executable:
                raise RuntimeError("Chromium is not installed.")
            if not profile:
                profile = self.directory / "profile"
            profile = pathlib.Path(profile)
            profile.mkdir(mode=0o700, parents=True, exist_ok=True)
            self.browser = self.spawn([
                executable, "--user-data-dir=" + str(profile.resolve()),
                "--no-first-run", "--no-default-browser-check",
                "--disable-dev-shm-usage", "--start-maximized", "about:blank"
            ])
            self.wait_for(lambda: self.run("xdotool", "search", "--onlyvisible", "--class", "chromium|Chromium"), self.browser, 25)
            self.settle()
        except BaseException:
            self.close()
            raise RuntimeError("Graphical Chromium startup failed during " + stage + ".") from None

    @staticmethod
    def choose_display():
        for _ in range(40):
            number = 90 + secrets.randbelow(800)
            if not pathlib.Path(f"/tmp/.X11-unix/X{number}").exists() and not pathlib.Path(f"/tmp/.X{number}-lock").exists():
                return f":{number}"
        raise RuntimeError("No unused X display.")

    def spawn(self, args):
        return subprocess.Popen(args, env=self.env, stdin=subprocess.DEVNULL,
                                stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                                start_new_session=True)

    def run(self, *args):
        return subprocess.run(args, env=self.env, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                              text=True, check=True, timeout=5).stdout.strip()

    def wait_for(self, check, process, timeout):
        deadline = time.monotonic() + timeout
        while time.monotonic() < deadline:
            if process.poll() is not None:
                raise RuntimeError("Desktop component exited.")
            try:
                if check():
                    return
            except (OSError, subprocess.SubprocessError):
                pass
            time.sleep(.2)
        raise RuntimeError("Desktop component timed out.")

    def check(self):
        if self.browser is None or self.browser.poll() is not None:
            raise RuntimeError("Graphical Chromium has exited.")

    def settle(self):
        time.sleep(.55)

    def current_url(self):
        # Last user-requested address, not a claim about redirects or active tabs.
        return self.url

    def set_viewport(self, width, height):
        # Sites always see the full graphical desktop, not the e-paper viewport.
        self.check()

    def key(self, key):
        self.check()
        self.run("xdotool", "key", "--clearmodifiers", key)
        self.settle()

    def paste(self, text):
        # Pass text through stdin, not command-line arguments or logs.
        process = subprocess.Popen(["xclip", "-selection", "clipboard", "-in", "-loops", "0", "-quiet"],
                                   env=self.env, stdin=subprocess.PIPE, stdout=subprocess.DEVNULL,
                                   stderr=subprocess.DEVNULL, start_new_session=True)
        try:
            process.stdin.write(text.encode("utf-8"))
            process.stdin.close()
            time.sleep(.15)
            self.key("ctrl+v")
        finally:
            stop_process(process, 1)

    def navigate(self, url):
        self.url = normalize_url(url)
        self.key("ctrl+l")
        self.paste(self.url)
        self.key("Return")
        time.sleep(1)

    def click(self, x, y):
        self.check()
        self.run("xdotool", "mousemove", str(min(WIDTH-1, int(x*WIDTH))),
                 str(min(HEIGHT-1, int(y*HEIGHT))), "click", "1")
        self.settle()

    def scroll(self, amount):
        self.check()
        self.run("xdotool", "click", "--repeat", str(max(1, min(10, abs(amount)//60))),
                 "4" if amount < 0 else "5")
        self.settle()

    def scroll_x(self, amount):
        self.check()
        self.run("xdotool", "click", "--repeat", str(max(1, min(10, abs(amount)//60))),
                 "6" if amount < 0 else "7")
        self.settle()

    def type(self, text):
        self.key("ctrl+a")
        self.paste(text)

    def enter(self): self.key("Return")
    def reload(self): self.key("ctrl+r")
    def back(self): self.key("alt+Left")
    def forward(self): self.key("alt+Right")
    def focus(self): return ""  # No DOM access. User selects Type explicitly.
    def search_anchor(self): return None

    def screenshot(self):
        self.check()
        path = self.directory / "frame.png"
        path.unlink(missing_ok=True)
        try:
            self.run("scrot", "-z", str(path))
            return path.read_bytes()
        finally:
            path.unlink(missing_ok=True)

    def reader(self):
        raise ValueError("Graphical browser has no DOM reader. Use the Text mode for unauthenticated articles.")

    def image(self): return None

    def close(self):
        for process in (self.browser, self.wm, self.xvfb):
            stop_process(process, 8 if process is self.browser else 3)
        self.browser = self.wm = self.xvfb = None
        self.runtime.cleanup()
