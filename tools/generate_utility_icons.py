"""Rasterize original vector paths into two-color LVGL icons at build-authoring time."""
from pathlib import Path
from tempfile import TemporaryDirectory
import subprocess
from PIL import Image

ROOT=Path(__file__).resolve().parents[1]
# Rounded hand-drawn forms and small leaves match the Moss icon family.
PATHS={
    "weather":'<circle cx="12" cy="11" r="5"/><path d="M12 2v3M12 17v3M3 11h3M18 11h3M5 4l2 2M17 6l2-2M5 18l2-2"/><path fill="white" d="M7 26q-3-5 3-7 1-7 8-4 4-4 8 1 6 1 4 7-1 3-5 3Z"/>',
    "calendar":'<path d="M5 8q9-2 22 0l-1 20H6ZM5 13h22M10 5v6M22 5v6M10 17h3m5 0h3m-11 5h3m5 0h3"/><path d="M27 7q2-5 4-6-1 5-4 6"/>',
    "alarm":'<circle cx="16" cy="17" r="10"/><path d="M16 10v7l5 3M6 7l4-4 3 1M26 7l-4-4-3 1M9 26l-3 4m17-4 3 4"/><path d="M14 4q2-4 4 0"/>',
    "reminders":'<path d="M7 7h19v22H6V7zm5-2h9v5h-9zM10 15l2 2 3-4m3 3h5m-13 5 2 2 3-4m3 3h5"/><path d="M25 5q3-4 6-3-2 4-6 3"/>',
    "email":'<path d="M3 9q13-2 26 0v17H3ZM3 9l13 11L29 9M3 26l10-9m16 9-10-9"/><path d="M17 7q1-6 7-6-1 6-7 6"/>',
    "news":'<path d="M5 4h21v24H5ZM26 12h3v14q0 2-3 2M9 9h13M9 13h6v6H9zm9 0h4m-4 4h4M9 23h13"/><path d="M3 5Q1 2 5 1"/>'
}
def main():
    lines=['/* Generated from the original paths in tools/generate_utility_icons.py. */','#include "assets.h"','#define K 0,0','#define W 255,255']
    with TemporaryDirectory() as directory:
        directory=Path(directory)
        for name,paths in PATHS.items():
            svg=directory/"icon.svg";png=directory/"icon.png"
            svg.write_text('<svg xmlns="http://www.w3.org/2000/svg" width="32" height="32" viewBox="0 0 32 32"><rect width="32" height="32" fill="white"/><g fill="none" stroke="black" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round">'+paths+'</g></svg>')
            subprocess.run(["inkscape",str(svg),"--export-filename="+str(png)],check=True,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
            pixels=list(Image.open(png).convert("L").getdata())
            lines.append("static const uint8_t "+name+"_data[]={")
            lines.extend(",".join("K" if p<150 else "W" for p in pixels[i:i+32])+"," for i in range(0,1024,32))
            lines.append("};")
            lines.append(f"const lv_image_dsc_t moss_{name}={{.header={{.magic=LV_IMAGE_HEADER_MAGIC,.cf=LV_COLOR_FORMAT_RGB565,.w=32,.h=32,.stride=64}},.data_size=sizeof({name}_data),.data={name}_data}};")
    (ROOT/"src/assets/utility_icons.c").write_text("\n".join(lines)+"\n")
if __name__=="__main__":main()
