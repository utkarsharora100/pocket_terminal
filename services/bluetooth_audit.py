"""Local BlueZ security inventory and bounded HCI metadata analysis."""
import collections
import re
import subprocess

import bluetooth
import common
import radio_tools

DEVICE = "org.bluez.Device1"
ADAPTER = "org.bluez.Adapter1"
CHARACTERISTIC = "org.bluez.GattCharacteristic1"
SERVICE = "org.bluez.GattService1"
SETTINGS = "bluetooth-audit.json"


def objects():
    try:
        import dbus
        bus = dbus.SystemBus()
        manager = dbus.Interface(bus.get_object("org.bluez", "/"), "org.freedesktop.DBus.ObjectManager")
        return manager.GetManagedObjects(timeout=8)
    except Exception as exc:
        raise RuntimeError("BlueZ D-Bus unavailable. Check Bluetooth service and permissions.") from exc


def yes(value):
    return "yes" if value else "no"


def controller_report():
    lines = []
    for path, entry in objects().items():
        if ADAPTER not in entry:
            continue
        props = entry[ADAPTER]
        lines.append(str(path).rsplit("/", 1)[-1])
        for field in ("Powered", "Discoverable", "Pairable"):
            lines.append(field + ": " + yes(props.get(field)))
        if props.get("Discoverable") or props.get("Pairable"):
            lines.append("Review visibility/pairing after lab use.")
    return "\n".join(lines) or "No Bluetooth controller found."


def paired_devices():
    lines = []
    for entry in objects().values():
        props = entry.get(DEVICE, {})
        if props.get("Paired"):
            address = str(props.get("Address", ""))
            if bluetooth.MAC.fullmatch(address):
                name = " ".join(str(props.get("Alias", address)).split())[:45]
                lines.append(address + "\t" + name)
    return "\n".join(lines) or "No paired devices. Pair an authorized lab device through Settings."


def pair_report():
    entries = objects()
    paired = [x[DEVICE] for x in entries.values() if DEVICE in x and x[DEVICE].get("Paired")]
    trusted_unpaired = sum(bool(x[DEVICE].get("Trusted")) and not bool(x[DEVICE].get("Paired"))
                          for x in entries.values() if DEVICE in x)
    return (f"Paired devices: {len(paired)}\nConnected paired: {sum(bool(x.get('Connected')) for x in paired)}"
            f"\nTrusted paired: {sum(bool(x.get('Trusted')) for x in paired)}"
            f"\nTrusted but unpaired: {trusted_unpaired}\n"
            "Review unnecessary trust. Pairing alone does not prove authenticated encryption.")


def select(address):
    if not bluetooth.MAC.fullmatch(address):
        raise ValueError("Invalid Bluetooth address.")
    if not any(x.get(DEVICE, {}).get("Paired") and str(x[DEVICE].get("Address", "")).upper() == address.upper()
               for x in objects().values()):
        raise ValueError("Choose a paired, authorized lab device.")
    common.write_json(SETTINGS, {"device": address.upper()})
    return "Selected paired device: " + address.upper()


def selected(entries):
    address = common.read_json(SETTINGS, {}).get("device", "")
    for path, entry in entries.items():
        props = entry.get(DEVICE, {})
        if props.get("Paired") and str(props.get("Address", "")).upper() == address:
            return str(path), props
    raise ValueError("Select a paired device first.")


def device_report():
    entries = objects()
    _, p = selected(entries)
    return ("Device: " + str(p.get("Alias", p.get("Address", "")))[:60] +
            "\nConnected: " + yes(p.get("Connected")) + "\nTrusted: " + yes(p.get("Trusted")) +
            "\nAddress type: " + str(p.get("AddressType", "unknown")) +
            "\nServices resolved: " + yes(p.get("ServicesResolved")) +
            "\nAdvertised service UUIDs: " + str(len(p.get("UUIDs", []))))


def gatt_report():
    entries = objects()
    path, props = selected(entries)
    if not props.get("Connected") or not props.get("ServicesResolved"):
        raise ValueError("Connect the paired lab device through Settings first.")
    services = 0
    lines = []
    uncertain = 0
    flags_count = 0
    for key, entry in entries.items():
        if not str(key).startswith(path + "/"):
            continue
        if SERVICE in entry:
            services += 1
        if CHARACTERISTIC not in entry:
            continue
        char = entry[CHARACTERISTIC]
        flags = [str(flag) for flag in char.get("Flags", [])]
        flags_count += 1
        writable = any(x in flags for x in ("write", "write-without-response", "authenticated-signed-writes"))
        declared = any(x in flags for x in ("encrypt-write", "encrypt-authenticated-write", "secure-write", "authorize"))
        if writable and not declared:
            uncertain += 1
        if len(lines) < 20:
            lines.append(str(char.get("UUID", "unknown")) + "\n" + ", ".join(flags))
    return (f"Services: {services}\nCharacteristics: {flags_count}\n"
            f"Writable, protection not declared: {uncertain}\n"
            "Flags are metadata, not proof of remote access-control weakness. No characteristic values are read or written.\n"
            + "\n".join(lines))


def local_hci():
    # btmon monitors this host's controllers; it is not an over-the-air third-party sniffer.
    adapters = sorted(str(path).rsplit("/", 1)[-1] for path, entry in objects().items() if ADAPTER in entry)
    if not adapters:
        raise ValueError("No Bluetooth controller.")
    match = re.fullmatch(r"hci(\d+)", adapters[0])
    if not match:
        raise ValueError("Unrecognized controller index.")
    exe = radio_tools.command("btmon", "-i", match.group(1))[0]
    argv = radio_tools.command("timeout", "--foreground", "--signal=INT", "--kill-after=2s", "8s",
                               exe, "-i", match.group(1), privileged=True)
    counts = collections.Counter()
    # Store no raw trace, addresses, payload bytes, command arguments or pairing values.
    with subprocess.Popen(argv, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                          stdin=subprocess.DEVNULL, text=True, errors="replace") as process:
        for line in process.stdout:
            event = re.match(r"^[<>]\s+(?:HCI\s+)?(Command|Event|ACL Data|SCO Data|ISO Data)\b", line)
            if event:
                counts[event.group(1)] += 1
        code = process.wait()
    if code not in (0, 124, 130):
        raise RuntimeError("btmon could not run. Check controller and existing administrator authorization.")
    return ("Local " + adapters[0] + " | 8 s\n" + "\n".join(
        name + ": " + str(counts[name]) for name in ("Command", "Event", "ACL Data", "SCO Data", "ISO Data")) +
        "\nNo raw traffic or pairing secrets saved.")


def call(action, value=""):
    if action == "select":
        return select(value)
    actions = {"controller": controller_report, "paired": paired_devices, "pairing": pair_report,
               "device": device_report, "gatt": gatt_report, "hci": local_hci}
    if action not in actions:
        raise ValueError("Unknown Bluetooth audit operation.")
    return actions[action]()
