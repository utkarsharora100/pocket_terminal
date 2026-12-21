#!/usr/bin/env python3
import sys, os
from common import config, write_json
import ai, gadgets, browser, notes, music
def settings(key,value):
    if key not in ("endpoint","model","theme","ocr"): raise ValueError("Unknown setting.")
    if key=="theme" and value not in ("Forest","Moon","Rain"): raise ValueError("Unknown theme.")
    if key=="ocr" and value not in ("local","online"): raise ValueError("Unknown OCR mode.")
    c=config(); c[key]=value; write_json("settings.json",c); return "Saved "+key+"."
def get(key):
    return str(config().get(key,""))
def main():
    actions={"chat":ai.chat,"devices":gadgets.devices,"connect":gadgets.connect,"scan":gadgets.scan,"browse":browser.page,"note-save":notes.save,"notes":notes.list_notes,"recognize":notes.recognize,"music-library":music.library,"music-download":music.download,"spotify":music.spotify,"set":settings,"get":get}
    if len(sys.argv)<2 or sys.argv[1] not in actions: raise ValueError("Unknown service action.")
    print(actions[sys.argv[1]](*sys.argv[2:]))
if __name__=="__main__":
    try: main()
    except Exception as exc:
        print("Error: "+str(exc),file=sys.stderr); sys.exit(1)
