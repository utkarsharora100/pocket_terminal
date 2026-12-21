import pathlib
import wifi, bluetooth
def devices(kind):
    if kind=="wifi":
        return wifi.call("scan")
    if kind=="bluetooth":
        return bluetooth.list_devices()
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
        return wifi.call("join",("psk" if password else "open")+"|"+identifier,password)
    if kind=="bluetooth":
        return bluetooth.call("connect",identifier)
    raise ValueError("USB/I2C/SPI devices are accessed via Linux drivers; no generic connect operation.")
def scan():
    return bluetooth.call("scan")
