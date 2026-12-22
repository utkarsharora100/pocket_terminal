"""Bounded capture lifecycle, using installed Aircrack-ng and tcpdump tools."""
import contextlib
import csv
import fcntl
import io
import json
import os
import pathlib
import re
import resource
import shutil
import signal
import subprocess
import sys
import time
import uuid

import capture_config
import common
import radio_tools

MAX_BYTES = 16 * 1024 * 1024
JOB = "capture-job.json"
LIMIT = 10
ID = re.compile(r"[0-9a-f]{32}\Z")


def root():
    path = common.STATE / "captures"
    path.mkdir(mode=0o700, exist_ok=True)
    return path


@contextlib.contextmanager
def idle_lock():
    fd = os.open(common.STATE / "capture.lock", os.O_CREAT | os.O_RDWR, 0o600)
    try:
        try:
            fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            raise RuntimeError("A capture is running. Stop it first.") from None
        yield fd
    finally:
        os.close(fd)  # A running worker inherits the same lock descriptor.


def active():
    try:
        with idle_lock():
            return False
    except RuntimeError:
        return True


def directory(job_id):
    if not ID.fullmatch(job_id):
        raise ValueError("Invalid capture ID.")
    return root() / job_id


def state():
    data = common.read_json(JOB, {})
    if not isinstance(data, dict):
        return {}
    return data


def paths(data):
    return directory(data["id"])


def build_command(config, folder):
    name, bssid = config["interface"], config["bssid"]
    if config["method"] == "survey":
        return ("airodump-ng", "--bssid", bssid, "--channel", config["channel"],
                "--output-format", "csv", "--write-interval", "5",
                "--background", "1", "--write", str(folder / "survey"), name)
    # Explicit BSSID restriction. No injection, disruption or credential processing.
    expression = "(wlan addr1 " + bssid + " or wlan addr2 " + bssid + " or wlan addr3 " + bssid + ")"
    return ("tcpdump", "-i", name, "-nn", "-U", "-s", "256", "-c", "20000", "-w", "-", expression)


def start():
    config = capture_config.ready()
    with idle_lock() as fd:
        devices = radio_tools.require_interface(config["interface"], "monitor")
        radio_tools.require_idle_phy(config["interface"], devices)
        folders = [p for p in root().iterdir() if p.is_dir() and ID.fullmatch(p.name)]
        if len(folders) >= LIMIT:
            raise RuntimeError("Archive holds 10 captures. Delete a saved capture first.")
        if shutil.disk_usage(root()).free < 64 * 1024 * 1024:
            raise RuntimeError("Less than 64 MiB free. Remove old captures.")
        job_id = uuid.uuid4().hex
        folder = directory(job_id)
        folder.mkdir(mode=0o700)
        tool, *args = build_command(config, folder)
        try:
            radio_tools.command(tool, *args, privileged=True)
        except Exception:
            folder.rmdir()
            raise
        data = {"id": job_id, "status": "starting", "config": config, "started": time.time()}
        common.write_json(JOB, data)
        try:
            subprocess.Popen([sys.executable, str(pathlib.Path(__file__).resolve()), "worker", job_id, str(fd)],
                             stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                             start_new_session=True, pass_fds=(fd,))
        except BaseException:
            data["status"] = "failed"
            common.write_json(JOB, data)
            raise
    return "Capture requested. Open Status to see progress."


def stop_process(process):
    if process.poll() is not None:
        return
    try:
        # sudo forwards signals to its command; timeout also imposes a hard bound.
        process.send_signal(signal.SIGINT)
    except PermissionError:
        # If sudo exec'd as root, the process group is still the worker-created group.
        if process.poll() is None and os.getpgid(process.pid) == process.pid:
            radio_tools.run("kill", "-INT", "--", "-" + str(process.pid), privileged=True, timeout=3)


def worker(job_id, lock_fd):
    # The inherited descriptor owns the exclusive lock until this process exits.
    data = state()
    if data.get("id") != job_id:
        return
    folder = paths(data)
    config = data["config"]
    process = None
    try:
        resource.setrlimit(resource.RLIMIT_FSIZE, (MAX_BYTES, MAX_BYTES))
        if config["method"] == "pcap":
            radio_tools.run("iw", "dev", config["interface"], "set", "channel", config["channel"], privileged=True)
        tool, *args = build_command(config, folder)
        exe = radio_tools.command(tool, *args)[0]
        # The timeout itself runs with existing administrator authorization.
        argv = radio_tools.command("timeout", "--foreground", "--signal=INT", "--kill-after=3s",
                                  config["duration"] + "s", exe, *args, privileged=True)
        output_path = folder / ("frames.pcap" if config["method"] == "pcap" else "tool-output.txt")
        with output_path.open("wb") as out, (folder / "tool.log").open("wb") as err:
            process = subprocess.Popen(argv, stdin=subprocess.DEVNULL, stdout=out, stderr=err, start_new_session=True)
            data["status"] = "running"
            common.write_json(JOB, data)
            stopped = False
            while process.poll() is None:
                if (folder / "stop").exists() and not stopped:
                    stop_process(process)
                    stopped = True
                time.sleep(.2)
            code = process.returncode
        data["status"] = "stopped" if stopped else ("complete" if code in (0, 124, 130) else "failed")
        data["exit_code"] = code
        if config["method"] == "survey":
            save_survey(folder, config["bssid"])
    except Exception as exc:
        data["status"] = "failed"
        data["error"] = str(exc)[:500]
        if process is not None and process.poll() is None:
            try:
                stop_process(process)
                process.wait(timeout=int(config["duration"]) + 5)
            except (OSError, RuntimeError, subprocess.SubprocessError):
                pass
    finally:
        data["finished"] = time.time()
        common.write_json(JOB, data)
        (folder / "result.json").write_text(json.dumps(data))
        os.close(lock_fd)


def survey_summary(folder, bssid, save_csv=False):
    source = folder / "survey-01.csv"
    if not source.is_file():
        return ""
    try:
        with source.open("rb") as stream:
            raw = stream.read(65536)
    except PermissionError:
        raw = radio_tools.run("head", "-c", "65536", str(source), privileged=True).encode()
    rows = csv.reader(io.StringIO(raw.decode("utf-8", "replace")))
    for row in rows:
        if len(row) >= 14 and row[0].strip().upper() == bssid:
            if save_csv:
                with (folder / "ap.csv").open("w", newline="") as stream:
                    writer = csv.writer(stream)
                    writer.writerow(["BSSID", "SSID", "channel", "signal", "security", "beacons"])
                    writer.writerow([bssid, row[13].strip()[:50], row[3].strip(), row[8].strip(), row[5].strip(), row[9].strip()])
            text = ("BSSID: " + bssid + "\nSSID: " + row[13].strip()[:50] +
                    "\nChannel: " + row[3].strip() + "\nSignal: " + row[8].strip() +
                    "\nSecurity: " + row[5].strip() + "\nBeacons: " + row[9].strip())
            return text
    return ""

def save_survey(folder, bssid):
    summary = survey_summary(folder, bssid, save_csv=True)
    if summary:
        (folder / "summary.txt").write_text(summary)
    # Only the selected AP summary is retained; discard raw client-list CSV.
    (folder / "survey-01.csv").unlink(missing_ok=True)
    (folder / "tool-output.txt").unlink(missing_ok=True)


def status():
    data = state()
    if not data.get("id"):
        return "No capture yet."
    live = active()
    status_name = data.get("status", "unknown")
    if not live and status_name in ("starting", "running"):
        status_name = "interrupted"
    config = data["config"]
    text = status_name.upper() + "\n" + config["interface"] + " | channel " + config["channel"]
    if live:
        left = max(0, int(config["duration"]) - int(time.time() - data["started"]))
        text += "\nApprox. " + str(left) + " seconds remaining"
    folder = paths(data)
    pcap = folder / "frames.pcap"
    if pcap.exists():
        text += "\nPCAP: " + str(pcap.stat().st_size) + " bytes"
    if (folder / "summary.txt").is_file():
        text += "\n" + (folder / "summary.txt").read_text()
    elif live and config["method"] == "survey":
        try:
            summary = survey_summary(folder, config["bssid"])
            if summary:
                text += "\n" + summary
        except (OSError, RuntimeError, subprocess.SubprocessError):
            pass
    if data.get("error"):
        text += "\n" + data["error"]
    if status_name == "failed" and (folder / "tool.log").is_file():
        with (folder / "tool.log").open("rb") as stream:
            text += "\n" + stream.read(1000).decode("utf-8", "replace")
    return text


def stop():
    data = state()
    if not active() or not data.get("id"):
        return "No active capture."
    (paths(data) / "stop").touch(mode=0o600)
    return "Stop requested. Refresh Status."


def archives():
    entries = sorted((p for p in root().iterdir() if p.is_dir() and ID.fullmatch(p.name)),
                     key=lambda p: p.stat().st_mtime, reverse=True)
    if not entries:
        return "No saved captures."
    return "\n".join(p.name[:8] + " | " + ("PCAP" if (p / "frames.pcap").exists() else "Survey") for p in entries)


def inspect(tool):
    with idle_lock():
        candidates = [p / "frames.pcap" for p in root().iterdir() if p.is_dir() and ID.fullmatch(p.name)
                      and (p / "frames.pcap").is_file()]
        if not candidates:
            raise ValueError("No saved PCAP. Select PCAP capture mode first.")
        path = max(candidates, key=lambda p: p.stat().st_mtime)
        if tool == "tcpdump":
            return radio_tools.run("tcpdump", "-nn", "-e", "-q", "-c", "20", "-r", str(path), timeout=15)
        return radio_tools.run("tshark", "-r", str(path), "-c", "30", "-T", "fields",
                               "-e", "frame.number", "-e", "frame.len", "-e", "_ws.col.Protocol",
                               timeout=25) or "No decoded frames."


def delete_latest():
    with idle_lock():
        entries = [p for p in root().iterdir() if p.is_dir() and ID.fullmatch(p.name)]
        if not entries:
            return "No saved captures."
        folder = max(entries, key=lambda p: p.stat().st_mtime)
        shutil.rmtree(folder)
        if state().get("id") == folder.name:
            common.write_json(JOB, {})
        return "Latest capture deleted."


def call(action, key="", value=""):
    if action in ("adapter-start", "adapter-stop"):
        name = capture_config.get()["interface"]
        if not name:
            raise ValueError("Select an adapter first.")
        return radio_tools.call(action.split("-")[1], name)
    if action == "set":
        with idle_lock():
            return capture_config.set_value(key, value)
    actions = {"config": capture_config.description, "start": start, "status": status,
               "stop": stop, "archive": archives, "tcpdump": lambda: inspect("tcpdump"),
               "tshark": lambda: inspect("tshark"), "delete": delete_latest,
               "path": lambda: str(root())}
    if action not in actions:
        raise ValueError("Unknown capture operation.")
    return actions[action]()


if __name__ == "__main__" and len(sys.argv) == 4 and sys.argv[1] == "worker":
    worker(sys.argv[2], int(sys.argv[3]))
