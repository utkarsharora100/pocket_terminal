"""Provider-specific browser entry points and setup requirements."""
from dataclasses import dataclass
import os
import tempfile
import common


@dataclass(frozen=True)
class Provider:
    name: str
    url: str
    guidance: str


ACCOUNTS = {
    "spotify": Provider("Spotify", "https://open.spotify.com/",
        "Sign in to Moss's Spotify website. Playback and account library use the website; no developer key. Browser playback depends on supported audio and DRM."),
    "youtube": Provider("YouTube Music", "https://music.youtube.com/",
        "Sign in with Google on the music website. No YouTube Data API key is needed. Native audio or protected downloads are not provided by the metadata API."),
    "gmail": Provider("Gmail", "https://mail.google.com/",
        "Sign in with your Google account on Moss. Gmail is a browser app, not a native mail API client."),
    "calendar": Provider("Google Calendar", "https://calendar.google.com/",
        "Open your Google account's calendar. Events sync through Google's website; no developer credentials."),
    "tasks": Provider("Google Tasks", "https://calendar.google.com/calendar/u/0/r/tasks",
        "Open your Google Tasks in Calendar. Your Google browser session is shared with Gmail and Calendar where supported."),
}


def request_open(provider):
    if provider not in ACCOUNTS:
        raise ValueError("Unknown account service.")
    # The LVGL process claims the request atomically. Only fixed provider
    # URLs may be queued; credentials never pass through the portal.
    fd, name = tempfile.mkstemp(prefix=".account-open-", dir=common.STATE)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            handle.write(ACCOUNTS[provider].url+"\n")
        os.replace(name, common.STATE/"account-open.txt")
    finally:
        if os.path.exists(name):
            os.unlink(name)
    return "Requested "+ACCOUNTS[provider].name+" on Moss. Use encrypted PC setup to sign into the Pi browser remotely, or sign in on Moss."
