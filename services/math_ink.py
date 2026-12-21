"""Offline handwriting recognition through the separate GPL-licensed Seshat executable."""
import os
import pathlib
import subprocess
from common import STATE

def installation():
    directory = pathlib.Path(os.environ.get("MOSS_SESHAT", str(STATE/"seshat"))).expanduser().resolve()
    if not (directory/"seshat").is_file() or not (directory/"Config/CONFIG").is_file():
        raise RuntimeError("Install Seshat with tools/install_math.sh, then try again.")
    return directory

def validate_ink(path):
    words = path.read_text().split()
    if len(words) < 4 or words[0] != "SCG_INK":
        raise ValueError("Draw an equation first.")
    try:
        count = int(words[1])
        if not 1 <= count <= 64:
            raise ValueError
        offset = 2
        for _ in range(count):
            n = int(words[offset]); offset += 1
            if not 1 <= n <= 4096:
                raise ValueError
            coords = words[offset:offset+2*n]
            if len(coords) != 2*n or any(not 0 <= int(v) <= 1024 for v in coords):
                raise ValueError
            offset += 2*n
        if offset != len(words):
            raise ValueError
    except (ValueError, IndexError):
        raise ValueError("Invalid ink data; clear and redraw.") from None

def recognize():
    path = STATE/"math.scgink"
    if not path.is_file():
        raise ValueError("Draw an equation first.")
    validate_ink(path)
    directory = installation()
    try:
        result = subprocess.run([str(directory/"seshat"), "-c", "Config/CONFIG", "-i",
                                 str(path.resolve())], cwd=directory, capture_output=True,
                                text=True, timeout=45, check=True)
    except subprocess.TimeoutExpired:
        raise RuntimeError("Recognition took too long. Try a shorter expression.") from None
    except subprocess.CalledProcessError as exc:
        raise RuntimeError("Seshat failed: "+(exc.stderr.strip()[-200:] or str(exc.returncode))) from None
    lines = [line.strip() for line in result.stdout.splitlines() if line.strip()]
    if not lines or len(lines[-1]) > 500:
        raise ValueError("No usable equation recognized. Redraw or type it.")
    # The documented CLI emits the recognized LaTeX on its last line.
    from math_solver import latex_to_text
    try:return latex_to_text(lines[-1])
    except ValueError:return lines[-1]
