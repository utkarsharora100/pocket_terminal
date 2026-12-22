"""Authenticated portal adapter for the Pi's private browser bridge."""
import json
import urllib.error
import common
import local_runtime

ACTIONS = {"remote_open", "remote_frame", "remote_click", "remote_text",
           "remote_key", "remote_scroll", "remote_back", "remote_reload", "remote_end"}


def execute(owner, action, value=""):
    if action not in ACTIONS:
        raise ValueError("Unknown account login action.")
    if action == "remote_open":
        health = local_runtime.ensure_browser()
        if health.get("engine") != "chromium":
            raise RuntimeError("Select Chromium in Device preferences before signing in.")
    try:
        raw, _, _ = common.request(
            local_runtime.bridge_url() + "/v1/browser",
            {"action": action, "owner": owner, "value": value},
            token=local_runtime.browser_token(), limit=2_000_000, timeout=55,
            allow_redirects=False)
        return json.loads(raw)
    except (OSError, ValueError, urllib.error.URLError) as exc:
        raise RuntimeError("Pi browser did not respond. Check Chromium and reopen the account.") from exc
