"""Three original bitmap faces for Solomon, generated as LVGL 9.3 fonts.
Each seven-number glyph stores a hand-authored five-bit row.
"""
from pathlib import Path
from PIL import Image,ImageDraw
ROOT=Path(__file__).resolve().parents[1]
# Printable ASCII in order; rows are hexadecimal (0..1f).
GLYPHS=[
"0 0 0 0 0 0 0","4 4 4 4 4 0 4","a a a 0 0 0 0","a a 1f a 1f a a","4 f 14 e 5 1e 4","19 19 2 4 8 13 13","c 12 14 8 15 12 d","4 4 8 0 0 0 0",
"2 4 8 8 8 4 2","8 4 2 2 2 4 8","0 4 15 e 15 4 0","0 4 4 1f 4 4 0","0 0 0 0 0 4 8","0 0 0 1f 0 0 0","0 0 0 0 0 0 4","1 2 2 4 8 8 10",
"e 11 13 15 19 11 e","4 c 4 4 4 4 e","e 11 1 2 4 8 1f","1e 1 1 6 1 1 1e","2 6 a 12 1f 2 2","1f 10 10 1e 1 1 1e","6 8 10 1e 11 11 e","1f 1 2 4 8 8 8","e 11 11 e 11 11 e","e 11 11 f 1 2 c",
"0 0 4 0 0 4 0","0 0 4 0 0 4 8","2 4 8 10 8 4 2","0 0 1f 0 1f 0 0","8 4 2 1 2 4 8","e 11 1 2 4 0 4","e 11 17 15 17 10 e",
"e 11 11 1f 11 11 11","1e 11 11 1e 11 11 1e","e 11 10 10 10 11 e","1e 11 11 11 11 11 1e","1f 10 10 1e 10 10 1f","1f 10 10 1e 10 10 10","e 11 10 17 11 11 f","11 11 11 1f 11 11 11","e 4 4 4 4 4 e","7 2 2 2 12 12 c","11 12 14 18 14 12 11","10 10 10 10 10 10 1f","11 1b 15 15 11 11 11","11 19 19 15 13 13 11","e 11 11 11 11 11 e","1e 11 11 1e 10 10 10","e 11 11 11 15 12 d","1e 11 11 1e 14 12 11","f 10 10 e 1 1 1e","1f 4 4 4 4 4 4","11 11 11 11 11 11 e","11 11 11 11 a a 4","11 11 11 15 15 1b 11","11 11 a 4 a 11 11","11 11 a 4 4 4 4","1f 1 2 4 8 10 1f",
"e 8 8 8 8 8 e","10 8 8 4 2 2 1","e 2 2 2 2 2 e","4 a 11 0 0 0 0","0 0 0 0 0 0 1f","8 4 2 0 0 0 0",
"0 0 e 1 f 11 f","10 10 1e 11 11 11 1e","0 0 e 11 10 11 e","1 1 f 11 11 11 f","0 0 e 11 1f 10 e","6 9 8 1e 8 8 8","0 e 11 11 f 1 e","10 10 1e 11 11 11 11","4 0 c 4 4 4 e","2 0 6 2 2 12 c","10 10 12 14 18 14 12","c 4 4 4 4 4 e","0 0 1a 15 15 11 11","0 0 1e 11 11 11 11","0 0 e 11 11 11 e","0 1e 11 11 1e 10 10","0 f 11 11 f 1 1","0 0 16 19 10 10 10","0 0 f 10 e 1 1e","8 8 1e 8 8 9 6","0 0 11 11 11 13 d","0 0 11 11 11 a 4","0 0 11 11 15 15 a","0 0 11 a 4 a 11","0 11 11 11 f 1 e","0 0 1f 2 4 8 1f",
"2 4 4 8 4 4 2","4 4 4 4 4 4 4","8 4 4 2 4 4 8","0 0 9 16 0 0 0"]
assert len(GLYPHS)==95
def bits(ch,style):
    rows=[int(v,16) for v in GLYPHS[ord(ch)-32].split()]
    raw=Image.new("1",(5,7),0)
    for y,r in enumerate(rows):
        for x in range(5):raw.putpixel((x,y),int(bool(r&(1<<(4-x)))))
    if style=="label":return raw
    if style=="console":
        out=Image.new("1",(6,9),0);out.paste(raw,(0,1));return out
    # Sign: doubled strokes and taller stepped corners, at native 7x10.
    out=raw.resize((6,10),Image.Resampling.NEAREST);bold=Image.new("1",(7,10),0);bold.paste(out,(0,0))
    for x in range(6):
        for y in range(10):
            if out.getpixel((x,y)):bold.putpixel((x+1,y),1)
    return bold
def pack(im):
    values=list(im.getdata());return bytes(sum((int(v!=0)<< (7-j)) for j,v in enumerate(values[i:i+8])) for i in range(0,len(values),8))
def gen():
    code=['#include "solomon_fonts.h"\n#include "lvgl/src/font/lv_font_fmt_txt.h"\n']
    preview=Image.new("RGB",(640,150),"#eeeadd");dr=ImageDraw.Draw(preview)
    for i,(style,line_height,advance) in enumerate([("label",10,6),("console",12,7),("sign",13,8)]):
        data=[];desc=["{0}"]
        for ch in map(chr,range(32,127)):
            im=bits(ch,style);w,h=im.size
            if ch==" ":desc.append(f"{{.adv_w={advance*16}}}");continue
            desc.append(f"{{.bitmap_index={len(data)},.adv_w={advance*16},.box_w={w},.box_h={h},.ofs_x=0,.ofs_y=0}}");data.extend(pack(im))
        p="sol_font_"+style
        code.append(f"static const uint8_t {p}_bits[]={{"+",".join(map(str,data))+"};\n")
        code.append(f"static const lv_font_fmt_txt_glyph_dsc_t {p}_glyphs[]={{"+",\n".join(desc)+"};\n")
        code.append(f"static const lv_font_fmt_txt_cmap_t {p}_map[]={{ {{.range_start=32,.range_length=95,.glyph_id_start=1,.type=LV_FONT_FMT_TXT_CMAP_FORMAT0_TINY}} }};\n")
        code.append(f"static const lv_font_fmt_txt_dsc_t {p}_data={{.glyph_bitmap={p}_bits,.glyph_dsc={p}_glyphs,.cmaps={p}_map,.cmap_num=1,.bpp=1,.bitmap_format=LV_FONT_FMT_TXT_PLAIN}};\n")
        code.append(f"const lv_font_t {p}={{.get_glyph_dsc=lv_font_get_glyph_dsc_fmt_txt,.get_glyph_bitmap=lv_font_get_bitmap_fmt_txt,.line_height={line_height},.base_line=1,.dsc=&{p}_data,.fallback=&lv_font_montserrat_12}};\n")
        dr.text((4,i*50+2),style.upper(),fill="black")
        for j,ch in enumerate("SOLOMON 1987 / Mugi: Backup complete!"):
            glyph=bits(ch,style).resize((bits(ch,style).width*2,bits(ch,style).height*2),Image.Resampling.NEAREST);preview.paste((0,0,0),(4+j*advance*2,i*50+19),glyph.convert("L").point(lambda p:255 if p else 0))
    (ROOT/"src/assets/solomon_fonts.c").write_text("".join(code))
    (ROOT/"src/assets/solomon_fonts.h").write_text('#pragma once\n#include "lvgl/lvgl.h"\n'+''.join(f"extern const lv_font_t sol_font_{s};\n" for s in ["label","console","sign"]))
    preview.save(ROOT/"design/font-preview.png")
if __name__=="__main__":gen()
