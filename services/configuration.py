"""Private local appearance configuration; no account credentials."""
import common

THEMES = ("Forest", "Moon", "Rain")


def get_setting(key):
    if key != "theme":
        raise ValueError("Unknown setting.")
    value = common.read_json("settings.json", {}).get("theme", "Forest")
    return value if value in THEMES else "Forest"


def set_setting(key, value):
    if key != "theme" or value not in THEMES:
        raise ValueError("Invalid appearance setting.")
    common.write_json("settings.json", {"theme": value})
    return "Saved theme."
