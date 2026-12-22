"""Detect browser support, not merely installed executable names."""
import importlib.util
import re
import shutil
import subprocess

def wpe_problem():
    cog = shutil.which("cog")
    if not cog or not shutil.which("WPEWebDriver"):
        return "Install Cog and WPEWebDriver."
    if not importlib.util.find_spec("selenium"):
        return "Install Selenium 4."
    try:
        output = subprocess.run([cog, "--version"], capture_output=True, text=True,
                                timeout=4, check=True)
        match = re.search(r"\b(\d+)\.(\d+)(?:\.(\d+))?", output.stdout + output.stderr)
        if not match:
            return "Could not determine Cog version."
        version = tuple(int(n or 0) for n in match.groups())
        if version < (0, 12, 0):
            return f"Cog {match.group()} lacks stable WebDriver automation. Select Chromium or upgrade Raspberry Pi OS."
    except (OSError, subprocess.SubprocessError):
        return "Could not run cog --version."
    return None

def chromium_problem():
    if not (shutil.which("chromium") or shutil.which("chromium-browser")):
        return "Install system Chromium."
    if not (importlib.util.find_spec("websocket") or importlib.util.find_spec("playwright")):
        return "Install python3-websocket for Chromium."
    return None


def graphical_problem():
    if not (shutil.which("chromium") or shutil.which("chromium-browser")):
        return "Install system Chromium."
    missing=[name for name in ("Xvfb","xauth","openbox","xdotool","xclip","scrot","x11vnc","websockify") if not shutil.which(name)]
    if missing:
        return "Run Moss setup to install graphical browser components: " + ", ".join(missing)
    from pathlib import Path
    if not Path("/usr/share/novnc/vnc.html").is_file():
        return "Install noVNC through Moss setup."
    return None
