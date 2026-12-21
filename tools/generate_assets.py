"""Generate LVGL font and monochrome icon C arrays from original vector artwork."""
import sys, subprocess, tempfile, xml.etree.ElementTree as ET
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
font_path, svg_path = sys.argv[1:3]
out = Path(sys.argv[3])
out.mkdir(parents=True, exist_ok=True)
font = ImageFont.truetype(font_path, 15)
bitmap, descriptors = [], ["{0}"]
for cp in range(32,127):
    char = chr(cp)
    x,y,r,b = font.getbbox(char, anchor="ls")
    w,h = max(0,r-x),max(0,b-y)
    image = Image.new("L",(max(1,w),max(1,h)))
    ImageDraw.Draw(image).text((-x,-y),char,font=font,fill=255,anchor="ls")
    bits=[int(p>=100) for p in image.getdata()] if w*h else []
    packed=[sum(v<<(7-j) for j,v in enumerate(bits[i:i+8])) for i in range(0,len(bits),8)]
    descriptors.append(f"{{.bitmap_index={len(bitmap)},.adv_w={round(font.getlength(char)*16)},.box_w={w},.box_h={h},.ofs_x={x},.ofs_y={-b}}}")
    bitmap.extend(packed)
fmt=lambda values:",\n".join(",".join(map(str,values[i:i+32])) for i in range(0,len(values),32))
ascent,descent=font.getmetrics()
(out/"patrick.c").write_text('/* Patrick Hand by Patrick Wagesreiter, SIL OFL 1.1; see LICENSE-Patrick-Hand.txt. */\n#include "lvgl/lvgl.h"\nstatic const uint8_t bits[]={\n'+fmt(bitmap)+'\n};\nstatic const lv_font_fmt_txt_glyph_dsc_t glyphs[]={\n'+',\n'.join(descriptors)+'\n};\nstatic const lv_font_fmt_txt_cmap_t cmap={.range_start=32,.range_length=95,.glyph_id_start=1,.type=LV_FONT_FMT_TXT_CMAP_FORMAT0_TINY};\nstatic const lv_font_fmt_txt_dsc_t dsc={.glyph_bitmap=bits,.glyph_dsc=glyphs,.cmaps=&cmap,.cmap_num=1,.bpp=1};\nconst lv_font_t moss_hand={.get_glyph_dsc=lv_font_get_glyph_dsc_fmt_txt,.get_glyph_bitmap=lv_font_get_bitmap_fmt_txt,.line_height='+str(ascent+descent)+',.base_line='+str(descent)+',.dsc=&dsc,.fallback=&lv_font_montserrat_14};\n')
ns="{http://www.w3.org/2000/svg}"
root=ET.parse(svg_path).getroot()
groups=[g for g in root.iter(ns+"g") if "scale(.78)" in g.attrib.get("transform","")]
mascot=next(g for g in root.iter(ns+"g") if "translate(226 12)" in g.attrib.get("transform",""))
names=["gadgets","music","chat","notes","browser","terminal","sprite"]
c=['#include "assets.h"']
with tempfile.TemporaryDirectory() as td:
    for name,g in zip(names,groups+[mascot]):
        g.attrib.pop("transform",None)
        view="-17 -24 43 40" if name!="sprite" else "-14 -12 26 24"
        g.set("fill","none");g.set("stroke","black");g.set("stroke-width","1.4");g.set("stroke-linejoin","round");g.set("stroke-linecap","round")
        raw=ET.tostring(g,encoding="unicode")
        s=Path(td)/"i.svg";p=Path(td)/"i.png"
        w,h=(40,32) if name!="sprite" else (20,19)
        s.write_text(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{view}" width="{w}" height="{h}"><rect x="-100" y="-100" width="200" height="200" fill="white"/>{raw}</svg>')
        subprocess.run(["inkscape",str(s),"--export-filename="+str(p),"--export-width="+str(w),"--export-height="+str(h)],check=True,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
        img=Image.open(p).convert("L")
        data=[v for pixel in img.getdata() for v in ([255,255] if pixel>=150 else [0,0])]
        c+=['static const uint8_t '+name+'_data[]={'+fmt(data)+'};',f'const lv_image_dsc_t moss_{name}={{.header={{.magic=LV_IMAGE_HEADER_MAGIC,.cf=LV_COLOR_FORMAT_RGB565,.w={w},.h={h},.stride={w*2}}},.data_size=sizeof({name}_data),.data={name}_data}};']
(out/"icons.c").write_text("\n".join(c)+"\n")
(out/"assets.h").write_text('#ifndef MOSS_ASSETS_H\n#define MOSS_ASSETS_H\n#include "lvgl/lvgl.h"\nLV_FONT_DECLARE(moss_hand);\n'+"\n".join("extern const lv_image_dsc_t moss_"+n+";" for n in names)+"\n#endif\n")
