import pathlib, subprocess, shutil
from common import run
def devices(kind):
    if kind=="wifi":
        return run(["nmcli","-t","-f","SSID,SIGNAL,SECURITY","device","wifi","list","--rescan","auto"])
    if kind=="bluetooth":
        return run(["bluetoothctl","devices"])
    paths={"usb":"/sys/bus/usb/devices","i2c":"/sys/bus/i2c/devices","spi":"/sys/bus/spi/devices"}
    root=pathlib.Path(paths[kind]); out=[]
    for p in sorted(root.glob("*")):
        parts=[p.name]
        for n in ("product","manufacturer","name","modalias"):
            try: parts.append((p/n).read_text().strip())
            except OSError: pass
        out.append(" | ".join(parts))
    if kind in ("i2c","spi"):
        out.extend(str(p) for p in pathlib.Path("/dev").glob("i2c-*" if kind=="i2c" else "spidev*"))
    return "\n".join(out) or "No enumerated devices. Check bus permissions and configuration."
def connect(kind, identifier, password=""):
    if kind=="wifi":
        args=["nmcli","device","wifi","connect",identifier]
        if password: args+=["password",password]
        return run(args,35)
    if kind=="bluetooth":
        import re
        if not re.fullmatch(r"(?:[0-9A-Fa-f]{2}:){5}[0-9A-Fa-f]{2}",identifier): raise ValueError("Enter Bluetooth MAC address.")
        return run(["bluetoothctl","connect",identifier],30)
    raise ValueError("USB/I2C/SPI devices are accessed via Linux drivers; no generic connect operation.")
def scan():
    if not shutil.which("bluetoothctl"): raise ValueError("Install BlueZ.")
    subprocess.run(["bluetoothctl","--timeout","8","scan","on"],capture_output=True,timeout=12)
    return devices("bluetooth")
