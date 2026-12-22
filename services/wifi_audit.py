"""Read-only Wi-Fi configuration and packet-metadata audit for a lab AP."""
import collections

import capture
import capture_config
import common
import radio_tools
import wifi

BASELINE = "wifi-audit-baseline.json"


def access_point():
    bssid = capture_config.get()["bssid"]
    if not bssid:
        raise ValueError("Set the authorized lab BSSID in Radio → Capture → Configure first.")
    # Use NetworkManager's existing scan cache. No active probe or radio change.
    raw = wifi.nm("-t", "-f", "BSSID,SSID,SECURITY,SIGNAL,CHAN",
                  "device", "wifi", "list", "--rescan", "no", timeout=8)
    rows = []
    for line in raw.splitlines():
        values = wifi.fields(line)
        if len(values) == 5:
            rows.append(dict(zip(("bssid", "ssid", "security", "signal", "channel"), values)))
    selected = next((row for row in rows if row["bssid"].upper() == bssid), None)
    if selected is None:
        raise RuntimeError("Lab AP not present in the managed Wi-Fi scan cache. Use Devices → Wi-Fi to refresh it.")
    selected["bssid"] = bssid
    same_name = [row for row in rows if row["ssid"] and row["ssid"] == selected["ssid"]]
    selected["same_name"] = len(same_name)
    selected["security_mismatch"] = any(row["security"] != selected["security"] for row in same_name)
    return selected


def security_note(value):
    value = value.upper()
    if value in ("", "--", "NONE", "OPEN", "OPN"):
        return "Open network: no link-layer encryption advertised."
    if "WEP" in value:
        return "Legacy WEP advertised; migrate to WPA2/3."
    if "WPA1" in value or "WPA" in value.split():
        return "Legacy WPA advertised; review configuration."
    if "WPA3" in value:
        return "WPA3 advertised; this is not proof of negotiated security."
    if "WPA2" in value:
        return "WPA2 advertised; review cipher and PMF configuration."
    if "OWE" in value:
        return "OWE advertised; encryption without peer authentication."
    return "Review advertised security manually."


def report(row):
    text = (row["ssid"][:60] + "\n" + row["bssid"] + "\nChannel: " + row["channel"] +
            "\nSignal: " + row["signal"] + "%\nSecurity: " + (row["security"] or "open") +
            "\n" + security_note(row["security"]))
    if row["same_name"] > 1:
        text += "\nSame-name APs: " + str(row["same_name"]) + ". Multiple APs can be legitimate."
    if row["security_mismatch"]:
        text += "\nReview security mismatch among same-name APs; not proof of impersonation."
    return text


def save_baseline():
    row = access_point()
    saved = {k: row[k] for k in ("bssid", "ssid", "channel", "security")}
    common.write_json(BASELINE, saved)
    return "Lab AP baseline saved.\n" + report(row)


def compare_baseline():
    row = access_point()
    baseline = common.read_json(BASELINE, {})
    if baseline.get("bssid") != row["bssid"]:
        return "No baseline for this BSSID. Save one on the known-good lab AP first."
    changed = [key for key in ("ssid", "channel", "security") if baseline.get(key) != row[key]]
    return ("Changed: " + ", ".join(changed) + ". Verify against the authorized AP configuration."
            if changed else "Matches saved advertised settings.") + "\n" + report(row)


def profile():
    active = [row for row in wifi.profiles() if row[4] and row[4] != "--"]
    if not active:
        return "No active managed Wi-Fi profile."
    lines = []
    # Only named, non-secret properties; never request --show-secrets.
    keys = {"key-mgmt": "Authentication", "pmf": "PMF policy", "proto": "Protocols", "pairwise": "Pairwise cipher"}
    for identifier, name, _, _, device in active[:3]:
        lines.append(name[:60] + " (" + device + ")")
        for key, label in keys.items():
            try:
                value = wifi.nm("-g", "802-11-wireless-security." + key,
                                "connection", "show", "uuid", identifier, timeout=4).strip()
            except RuntimeError:
                value = "not reported"
            lines.append(label + ": " + (value[:100] or "default/unspecified"))
    lines.append("Profile policy is not the negotiated link security.")
    return "\n".join(lines)


def frame_counts():
    with capture.idle_lock():
        paths = [p / "frames.pcap" for p in capture.root().iterdir() if p.is_dir() and capture.ID.fullmatch(p.name)
                 and (p / "frames.pcap").is_file()]
        if not paths:
            raise ValueError("No PCAP in the capture archive.")
        path = max(paths, key=lambda p: p.stat().st_mtime)
        raw = radio_tools.run("tshark", "-n", "-r", str(path), "-c", "20000",
                              "-T", "fields", "-e", "wlan.fc.type_subtype", timeout=45)
    counts = collections.Counter()
    for line in raw.splitlines():
        try:
            counts[int(line, 0)] += 1
        except ValueError:
            continue
    total = sum(counts.values())
    return (f"Decoded 802.11 frames: {total}\nBeacons: {counts[8]}\n"
            f"Authentication frames: {counts[11]}\nDisassociation: {counts[10]}\n"
            f"Deauthentication: {counts[12]}\n"
            "Counts alone do not establish an attack. Review against expected lab activity.")


def call(action):
    actions = {"ap": lambda: report(access_point()), "save": save_baseline,
               "compare": compare_baseline, "profile": profile, "frames": frame_counts}
    if action not in actions:
        raise ValueError("Unknown Wi-Fi audit operation.")
    return actions[action]()
