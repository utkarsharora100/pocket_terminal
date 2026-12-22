"""Own the launch, status, timeout and explicit shutdown of the LAN portal."""
import contextlib
import fcntl
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time

import common
from . import network, tls, onboarding
from .server import SetupServer
from .session import PairingSession

PORT, TTL = 8443, 600
STATUS, RESULT, STOP = "setup-web-active.json", "setup-web-result.json", "setup-web.stop"


@contextlib.contextmanager
def lock(name, blocking=True):
    with os.fdopen(os.open(common.STATE/name, os.O_RDWR|os.O_CREAT, 0o600), "r+") as fd:
        fcntl.flock(fd, fcntl.LOCK_EX | (0 if blocking else fcntl.LOCK_NB))
        try:
            yield
        finally:
            fcntl.flock(fd, fcntl.LOCK_UN)


def active():
    try:
        with lock("setup-web-server.lock", blocking=False):
            return False
    except BlockingIOError:
        return True


def status():
    if active():
        state = common.read_json(STATUS, {})
        if state and state["expires"] > time.time():
            return ("Open on PC (10 min):\n"+state["url"]+
                    "\nCode: "+state["code"]+
                    ("\n"+state["hostname_url"] if state.get("hostname_url") else "")+
                    "\nVerify TLS SHA-256:\n"+state["fingerprint"]+
                    "\nCloses after save or 10 minutes.")
        return "Setup website starting or closing."
    result = common.read_json(RESULT, {})
    return "Setup website stopped. "+result.get("message", "Start to create a temporary pairing code.")


def serve():
    with lock("setup-web-server.lock", blocking=False):
        (common.STATE/STOP).unlink(missing_ok=True)
        try:
            target = network.discover()
            with tempfile.TemporaryDirectory(prefix="setup-tls-", dir=common.STATE) as directory:
                context, fingerprint = tls.create(target, directory)
                session = PairingSession(TTL)
                with SetupServer(target, PORT, context, session) as server:
                    common.write_json(STATUS, {"url":server.origin, "code":session.code, "fingerprint":fingerprint,
                        "hostname_url":f"https://{target.hostname}:{PORT}" if target.hostname else "", "expires":time.time()+TTL})
                    while not session.done and not (common.STATE/STOP).exists():
                        server.handle_request()
                    session.closed = True
        except ValueError as exc:
            common.write_json(RESULT, {"message":str(exc)})
        except (OSError, subprocess.SubprocessError):
            common.write_json(RESULT, {"message":"Could not start HTTPS setup. Check OpenSSL, LAN and port 8443."})
        finally:
            (common.STATE/STATUS).unlink(missing_ok=True)
            (common.STATE/STOP).unlink(missing_ok=True)


def call(action):
    if action == "first-run":
        if not onboarding.pending():
            return "Initial setup already completed. Open Settings → PC setup to change configuration."
        return call("start")
    if action == "skip":
        onboarding.complete()
        call("stop")
        return "Setup skipped. Open Settings → PC setup whenever you are ready."
    if action == "restart":
        call("stop")
        for _ in range(30):
            if not active():
                return call("start")
            time.sleep(.2)
        raise RuntimeError("Setup website is still closing. Try again in a moment.")
    if action == "status":
        return status()
    if action == "stop":
        if active():
            (common.STATE/STOP).touch(mode=0o600)
        return "Setup website closing."
    if action != "start":
        raise ValueError("Unknown setup website action.")
    with lock("setup-web-launch.lock"):
        if active():
            return status()
        (common.STATE/STATUS).unlink(missing_ok=True)
        (common.STATE/RESULT).unlink(missing_ok=True)
        script = Path(__file__).resolve().parents[1]/"setup_web.py"
        with (common.STATE/"setup-web.log").open("ab") as log:
            child = subprocess.Popen([sys.executable, str(script), "serve"], stdin=subprocess.DEVNULL,
                                     stdout=log, stderr=log, start_new_session=True)
        for _ in range(175):
            if active() and (common.STATE/STATUS).exists():
                return status()
            if child.poll() is not None:
                break
            time.sleep(.2)
        if child.poll() is None:
            child.terminate()
        raise RuntimeError(common.read_json(RESULT, {}).get("message", "Setup website did not start. Check setup-web.log and Wi-Fi."))
