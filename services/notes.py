from common import STATE, run
from datetime import datetime, timezone
import pathlib
def save(text):
    if not text.strip(): raise ValueError("Nothing to save.")
    directory=STATE/"notes"; directory.mkdir(exist_ok=True)
    file=directory/(datetime.now(timezone.utc).strftime("%Y%m%d-%H%M%S-%f")+".txt")
    file.write_text(text,encoding="utf-8"); return "Saved "+file.name
def list_notes():
    files=sorted((STATE/"notes").glob("*.txt"),reverse=True)
    return "\n\n".join(f.name+"\n"+f.read_text()[:1000] for f in files[:20]) or "No saved notes."
def recognize(mode):
    file=STATE/"ink.pgm"
    if mode=="online":
        from ai import transcribe
        return transcribe(file)
    if mode!="local": raise ValueError("Unknown recognition mode.")
    result=run(["tesseract",str(file),"stdout","--psm","7"],30)
    return result or "[unreadable - edit before saving]"
