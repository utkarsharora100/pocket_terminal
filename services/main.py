#!/usr/bin/env python3
"""Explicit service registry for device administration and radio inspection."""
import platform
import shutil
import sys

import capture
import bluetooth_audit
import wifi_audit
import radio_tools
import bluetooth
import gadgets
import radio
import wifi
from configuration import set_setting, get_setting


def diagnostics():
    lines = [platform.system() + " " + platform.machine(), "Kernel: " + platform.release()]
    for program in ("iw", "nmcli", "bluetoothctl", "nexutil", "airmon-ng", "airodump-ng", "tcpdump", "tshark"):
        lines.append(program + ": " + ("available" if shutil.which(program) else "not installed"))
    return "\n".join(lines)


def main():
    actions = {"setup-status": diagnostics, "devices": gadgets.devices,
               "wifi": wifi.call, "bluetooth": bluetooth.call, "radio": radio.call,
               "radio-tools": radio_tools.call, "capture": capture.call,
               "wifi-audit": wifi_audit.call, "bt-audit": bluetooth_audit.call,
               "set": set_setting, "get": get_setting}
    if len(sys.argv) < 2 or sys.argv[1] not in actions:
        raise ValueError("Unknown service action.")
    args = sys.argv[2:]
    if args == ["--stdin"]:
        args = [v.decode("utf-8") for v in sys.stdin.buffer.read(16000).split(b"\0")[:-1]]
    print(actions[sys.argv[1]](*args))


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        print("Error: " + str(exc), file=sys.stderr)
        sys.exit(1)
