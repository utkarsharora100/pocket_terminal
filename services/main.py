#!/usr/bin/env python3
import sys, os
from common import config, write_json
import math_ink, math_solver, weather, news, lm_discovery, setup_web
import ai, gadgets, browser, notes, music, playback, browser_client, local_runtime, youtube_local, music_catalog, wifi, bluetooth
def settings(key,value):
    if key not in ("endpoint","model","theme","ocr"): raise ValueError("Unknown setting.")
    if key=="theme" and value not in ("Forest","Moon","Rain"): raise ValueError("Unknown theme.")
    if key=="ocr" and value not in ("local","online"): raise ValueError("Unknown OCR mode.")
    c=config(); c[key]=value; write_json("settings.json",c); return "Saved "+key+"."
def get(key):
    return str(config().get(key,""))
def main():
    actions={"setup-web":setup_web.call,"lm-discover":lm_discovery.discover,"weather-places":weather.places,"weather-forecast":weather.forecast,"news-headlines":news.headlines,"math-recognize":math_ink.recognize,"math-solve":math_solver.solve,"chat":ai.chat,"lm-check":ai.check_models,"setup-status":local_runtime.status,"devices":gadgets.devices,"wifi":wifi.call,"bluetooth":bluetooth.call,"connect":gadgets.connect,"scan":gadgets.scan,"browse":browser.page,"web":browser_client.browse,"soloist":playback.soloist,"soloist-setup":playback.soloist_setup,"browser-setup":local_runtime.setup_browser,"youtube":youtube_local.call,"note-save":notes.save,"notes":notes.list_notes,"recognize":notes.recognize,"music-library":music.library,"music-catalog":music_catalog.catalog,"music-download":music.download,"spotify":music.spotify,"set":settings,"get":get}
    if len(sys.argv)<2 or sys.argv[1] not in actions: raise ValueError("Unknown service action.")
    args=sys.argv[2:]
    if args==["--stdin"]:
        raw=sys.stdin.buffer.read(16000)
        args=[v.decode("utf-8") for v in raw.split(b"\0")[:-1]]
    print(actions[sys.argv[1]](*args))
if __name__=="__main__":
    try: main()
    except Exception as exc:
        print("Error: "+str(exc),file=sys.stderr); sys.exit(1)
