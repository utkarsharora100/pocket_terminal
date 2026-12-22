"""Validated, local capture preferences for a specifically authorized lab AP."""
import common
from radio_tools import BSSID, valid_interface

DEFAULTS = {"interface": "", "bssid": "", "channel": "1", "duration": "30", "method": "survey"}
FILENAME = "capture-settings.json"


def validate(key, value):
    if key == "interface":
        return valid_interface(value)
    if key == "bssid":
        if not BSSID.fullmatch(value) or int(value[:2], 16) & 1 or value == "00:00:00:00:00:00":
            raise ValueError("Enter the lab access point BSSID (unicast MAC address).")
        return value.upper()
    if key == "channel":
        if not value.isascii() or not value.isdigit() or not 1 <= int(value) <= 196:
            raise ValueError("Channel must be 1–196 and supported by the selected adapter.")
        return str(int(value))
    if key == "duration" and value in ("15", "30", "60"):
        return value
    if key == "method" and value in ("survey", "pcap"):
        return value
    raise ValueError("Invalid capture setting.")


def get():
    raw = common.read_json(FILENAME, {})
    if not isinstance(raw, dict):
        raise ValueError("Invalid capture settings.")
    data = DEFAULTS.copy()
    for key in data:
        if raw.get(key):
            data[key] = validate(key, raw[key])
    return data


def set_value(key, value):
    data = get()
    data[key] = validate(key, value.strip())
    common.write_json(FILENAME, data)
    return description(data)


def description(data=None):
    data = data or get()
    return ("Adapter: " + (data["interface"] or "not selected") +
            "\nLab BSSID: " + (data["bssid"] or "not set") +
            "\nChannel: " + data["channel"] +
            "\nDuration: " + data["duration"] + " s" +
            "\nMode: " + ("AP statistics (CSV)" if data["method"] == "survey" else "Raw frames (PCAP)"))


def ready():
    data = get()
    if not data["interface"] or not data["bssid"]:
        raise ValueError("Set the interface and authorized lab BSSID before capture.")
    return data
