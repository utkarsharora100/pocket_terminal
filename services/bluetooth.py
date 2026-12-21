"""BlueZ control surface using bounded bluetoothctl requests."""
import os
import re
import subprocess

MAC=re.compile(r"(?:[0-9A-Fa-f]{2}:){5}[0-9A-Fa-f]{2}")

def bt(*args,timeout=12):
    try:
        p=subprocess.run(["bluetoothctl","--timeout",str(timeout),*args],text=True,
                         capture_output=True,timeout=timeout+5,env=dict(os.environ,LC_ALL="C"))
    except FileNotFoundError as exc:raise RuntimeError("Install BlueZ (bluetoothctl).") from exc
    output=re.sub(r"\x1b\[[0-?]*[ -/]*[@-~]","",p.stdout+"\n"+p.stderr).strip()
    if p.returncode or re.search(r"Failed to |No default controller|not available|org\.bluez\.Error",output,re.I):
        raise RuntimeError(output[-600:] or "Bluetooth command failed.")
    return output

def list_devices(paired=False):
    if paired:
        try:raw=bt("paired-devices")
        except RuntimeError:raw=bt("devices","Paired")
        # Older bluetoothctl may treat the filter as an invalid command without a nonzero exit.
        if "Invalid" in raw or "Unknown" in raw:raw=bt("devices","Paired")
    else:raw=bt("devices")
    items=[]
    for line in raw.splitlines():
        m=re.search(r"\bDevice ("+MAC.pattern+r")\s*(.*)",line)
        if m:
            address=m.group(1);name=" ".join(m.group(2).split()) or address
            row=address+"\t"+name+"\t"+address
            if row not in items:items.append(row)
    return "\n".join(items[:30]) or "No Bluetooth devices found."

def call(action,target="",value=""):
    if action=="status":return bt("show")
    if action=="scan":
        bt("scan","on",timeout=8)
        return list_devices()
    if action=="paired":return list_devices(True)
    if action in ("on","off"):
        bt("power",action);return bt("show")
    if action in ("visible","hidden"):
        if action=="visible":bt("discoverable-timeout","120")
        bt("discoverable","on" if action=="visible" else "off")
        return bt("show")
    if action in ("pairable-on","pairable-off"):
        bt("pairable","on" if action=="pairable-on" else "off")
        return bt("show")
    if not MAC.fullmatch(target):raise ValueError("Invalid Bluetooth device address.")
    if action=="pair":
        # Explicit user-requested Just Works pairing. Never auto-confirm a PIN/passkey.
        bt("--agent","NoInputNoOutput","pair",target,timeout=35)
        info=bt("info",target)
        if not re.search(r"Paired:\s+yes",info):raise RuntimeError("Pairing did not complete. A PIN/passkey device needs an interactive BlueZ agent.")
        return info
    if action in ("connect","disconnect","trust","untrust","remove","info"):
        result=bt(action,target,timeout=30 if action=="connect" else 12)
        return result or "Bluetooth command completed."
    raise ValueError("Unknown Bluetooth action.")
