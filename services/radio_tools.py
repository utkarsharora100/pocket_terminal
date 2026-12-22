"""Allowlisted adapter operations; no shell, process killing, or driver patching."""
import json
import os
import re
import shutil
import subprocess

import radio

IFACE = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,14}\Z")
BSSID = re.compile(r"(?:[0-9A-Fa-f]{2}:){5}[0-9A-Fa-f]{2}\Z")


def valid_interface(value):
    if not IFACE.fullmatch(value):
        raise ValueError("Enter a valid wireless interface name.")
    return value


def inventory():
    phy = None
    name = None
    result = {}
    for line in radio.iw("dev").splitlines():
        line = line.strip()
        if line.startswith("phy#"):
            phy = line[4:]
            name = None
        elif line.startswith("Interface "):
            name = line.split(maxsplit=1)[1]
            result[name] = {"phy": phy, "type": ""}
        elif line.startswith("type ") and name is not None:
            result[name]["type"] = line.split(maxsplit=1)[1]
    return result


def command(program, *args, privileged=False):
    exe = shutil.which(program)
    if not exe:
        raise RuntimeError("Missing tool: " + program + ". Run setup.sh.")
    argv = [exe, *args]
    if privileged and os.geteuid() != 0:
        sudo = shutil.which("sudo")
        if not sudo:
            raise RuntimeError("Administrator authorization is required.")
        argv = [sudo, "-n", "--", *argv]
    return argv


def run(program, *args, privileged=False, timeout=15):
    result = subprocess.run(command(program, *args, privileged=privileged),
                            text=True, capture_output=True, timeout=timeout)
    if result.returncode:
        raise RuntimeError((result.stderr or result.stdout or "Command failed.").strip()[-1000:])
    return result.stdout.strip()


def require_interface(name, mode=None):
    name = valid_interface(name)
    devices = inventory()
    if name not in devices:
        raise ValueError("Interface not found. Refresh Interfaces.")
    if mode and devices[name]["type"] != mode:
        raise ValueError("Select an interface in " + mode + " mode.")
    return devices


def require_idle_phy(name, devices):
    """Do not change a radio shared with an active connection."""
    for interface, info in devices.items():
        if info["phy"] != devices[name]["phy"]:
            continue
        if info["type"] == "managed":
            if "Not connected" not in radio.iw("dev", interface, "link"):
                raise RuntimeError("Radio is connected. Use an idle adapter or disconnect locally first.")
        addresses = json.loads(run("ip", "-j", "address", "show", "dev", interface))
        if any(addr.get("scope") == "global" for row in addresses for addr in row.get("addr_info", [])):
            raise RuntimeError("Radio has a network address. Use an idle adapter.")


def airmon(action, name=""):
    if action in ("list", "check"):
        return run("airmon-ng", *(["check"] if action == "check" else []), privileged=True) or "No entries."
    if action not in ("start", "stop"):
        raise ValueError("Unknown adapter action.")
    devices = require_interface(name, "managed" if action == "start" else "monitor")
    require_idle_phy(name, devices)
    result = run("airmon-ng", action, name, privileged=True, timeout=25)
    return result[-800:] + "\n\n" + radio.interfaces()


def call(action, value=""):
    if action in ("list", "check"):
        return airmon(action)
    if action == "choices":
        return "\n".join(name + "\t" + info["type"] for name, info in inventory().items()) or "No wireless interfaces."
    if action == "nexmon":
        report = radio.driver()
        if not shutil.which("nexutil"):
            return report
        import capture_config
        name = capture_config.get()["interface"]
        if not name:
            return report + "\nSelect the Nexmon adapter to query firmware."
        require_interface(name)
        try:
            return report + "\n" + run("nexutil", "-I", name, "-V", privileged=True) + "\n" + run("nexutil", "-I", name, "-m", privileged=True)
        except (RuntimeError, subprocess.SubprocessError) as exc:
            return report + "\nNexmon query: " + str(exc)[:350]
    if action in ("start", "stop"):
        # Import lazily; capture manager also uses radio_tools.
        import capture
        with capture.idle_lock():
            return airmon(action, value)
    raise ValueError("Unknown radio tool action.")
