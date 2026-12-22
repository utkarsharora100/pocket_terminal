"""Device-local state, separate from Moss Mayhem."""
import json
import os
import pathlib
import tempfile

STATE = pathlib.Path(os.environ.get("THORNROOT_STATE", pathlib.Path.home() / ".local/share/thornroot"))
STATE.mkdir(parents=True, exist_ok=True, mode=0o700)


def read_json(name, default):
    try:
        return json.loads((STATE / name).read_text())
    except FileNotFoundError:
        return default


def write_json(name, value):
    fd, tmp = tempfile.mkstemp(prefix="." + name + ".", dir=STATE)
    try:
        with os.fdopen(fd, "w") as stream:
            json.dump(value, stream)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(tmp, STATE / name)
    finally:
        pathlib.Path(tmp).unlink(missing_ok=True)
