"""Read-only inspection of Linux wireless hardware and capabilities."""
import pathlib
import platform
import shutil
import subprocess


def iw(*args):
    if not shutil.which("iw"):
        raise RuntimeError("Install iw using Thornroot setup.")
    result = subprocess.run(["iw", *args], text=True, capture_output=True, timeout=8)
    if result.returncode:
        raise RuntimeError(result.stderr.strip() or "Wireless inspection failed.")
    return result.stdout.strip()


def interfaces():
    return iw("dev") or "No wireless interfaces found."


def capabilities():
    raw = iw("list")
    lines = []
    in_modes = False
    for line in raw.splitlines():
        item = line.strip()
        if item.startswith("Wiphy "):
            lines.append(item)
            in_modes = False
        elif item == "Supported interface modes:":
            lines.append(item)
            in_modes = True
        elif in_modes and item.startswith("*"):
            lines.append("  " + item)
        elif in_modes and item:
            in_modes = False
    return "\n".join(lines) or "No wireless radio capabilities reported."


def driver():
    lines = ["Kernel: " + platform.release(),
             "nexutil: " + ("installed" if shutil.which("nexutil") else "not found")]
    for path in sorted(pathlib.Path("/sys/class/net").glob("*")):
        if not (path / "phy80211").exists():
            continue
        driver_path = path / "device/driver"
        lines.append(path.name + ": " + (driver_path.resolve().name if driver_path.exists() else "unknown driver"))
    lines.append("Monitor capability does not prove that capture works. Verify firmware separately.")
    return "\n".join(lines)


def call(action):
    actions = {"interfaces": interfaces, "capabilities": capabilities, "driver": driver}
    if action not in actions:
        raise ValueError("Unknown radio inspection action.")
    return actions[action]()
