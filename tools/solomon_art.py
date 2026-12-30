"""Original one-bit workshop illustrations, rendered at the device resolution."""
from PIL import Image, ImageDraw
from pathlib import Path
def scene(w,h): 
    im=Image.new("1",(w,h),1);return im,ImageDraw.Draw(im)
def robot(d,x,y,working=False):
    d.line((x+12,y+1,x+12,y+7),fill=0,width=1);d.ellipse((x+10,y,x+14,y+4),fill=0)
    d.rounded_rectangle((x+3,y+7,x+23,y+23),radius=4,outline=0,width=2,fill=1)
    d.rounded_rectangle((x+6,y+10,x+20,y+20),radius=2,fill=0)
    for a in (9,15):d.rectangle((x+a,y+13,x+a+1,y+16),fill=1)
    d.rectangle((x+8,y+24,x+19,y+35),outline=0,fill=1)
    d.rectangle((x+11,y+27,x+16,y+30),fill=0)
    d.line((x+8,y+25,x+3,y+30,x+3,y+32),fill=0,width=2)
    d.line((x+19,y+25,x+25,y+(22 if working else 31)),fill=0,width=2)
    d.rectangle((x+7,y+35,x+11,y+38),fill=0);d.rectangle((x+16,y+35,x+20,y+38),fill=0)
def crt(d,x,y):
    d.rounded_rectangle((x,y,x+46,y+35),radius=3,outline=0,width=2,fill=1)
    d.rounded_rectangle((x+4,y+4,x+34,y+28),radius=4,fill=0)
    d.line((x+10,y+12,x+15,y+16,x+10,y+20),fill=1,width=2);d.line((x+19,y+20,x+26,y+20),fill=1)
    for a in (9,15,21):d.ellipse((x+38,y+a,x+41,y+a+3),fill=0)
    d.polygon((x+6,y+35,x+40,y+35,x+45,y+42,x+2,y+42),outline=0,fill=1)
    for a in range(7,40,4):d.point((x+a,y+39),fill=0)
def tape(d,x,y):
    d.rectangle((x,y,x+50,y+44),outline=0,width=2,fill=1)
    for a in (4,28):
        d.ellipse((x+a,y+4,x+a+18,y+22),fill=0)
        for dx,dy in ((7,3),(3,12),(12,12)):d.rectangle((x+a+dx,y+4+dy,x+a+dx+3,y+7+dy),fill=1)
        d.ellipse((x+a+7,y+11,x+a+11,y+15),fill=1)
    d.line((x+12,y+22,x+20,y+27,x+35,y+27,x+37,y+22),fill=0)
    d.rectangle((x+6,y+31,x+44,y+39),outline=0)
    for a in range(10,38,7):d.rectangle((x+a,y+33,x+a+3,y+36),fill=0)
def radio(d,x,y):
    d.line((x+24,y+5,x+25,y+23),fill=0,width=2)
    d.arc((x+8,y-5,x+42,y+20),0,180,fill=0,width=2)
    d.line((x+9,y+7,x+36,y-1),fill=0,width=2)
    d.rectangle((x+5,y+25,x+45,y+43),outline=0,width=2,fill=1)
    d.rectangle((x+9,y+29,x+25,y+36),fill=0)
    for a in range(30,42,3):d.line((x+a,y+29,x+a,y+38),fill=0)
def workshop():
    im,d=scene(250,76)
    d.polygon([(0,17),(36,2),(210,2),(250,17),(250,21),(0,21)],fill=0)
    for x in range(5,245,8):d.line((x,18,x+13,8),fill=1)
    for x in (4,245):d.rectangle((x,21,x+3,75),fill=0)
    for x in (65,171):d.line((x,21,x,66),fill=0)
    for x in (10,80,180):
        d.rectangle((x,24,x+19,29),outline=0)
        for a in range(x+2,x+18,4):d.point((a,26),fill=0)
    for x in range(0,250,5):d.point((x,74),fill=0)
    d.rectangle((7,67,242,70),fill=0)
    crt(d,12,25);robot(d,68,32);tape(d,112,24);radio(d,194,23)
    return im
def instrument(kind):
    im,d=scene(88,72)
    d.rectangle((0,0,87,71),outline=0)
    d.line((1,11,86,11),fill=0);d.line((1,67,86,67),fill=0)
    for x in range(3,85,6):d.point((x,4),fill=0)
    robot(d,4,27,True)
    if kind=="radio":radio(d,35,19)
    elif kind=="terminal":crt(d,37,22)
    elif kind=="scope":
        d.rectangle((32,23,82,63),outline=0,width=2)
        d.rectangle((35,27,79,50),fill=0)
        d.line((37,40,44,40,48,31,54,46,60,35,65,40,77,40),fill=1,width=2)
        for x in (40,52,64):d.ellipse((x,54,x+6,60),outline=0)
    elif kind=="robot":robot(d,49,25)
    else:tape(d,34,20)
    return im
def descriptor(name,im):
    # LVGL indexed images use an RGBA palette (black, white) then packed rows.
    w,h=im.size;stride=(w+7)//8
    raw=bytes([0,0,0,255,255,255,255,255])+im.tobytes()
    data=",\n".join(",".join(str(v) for v in raw[i:i+32]) for i in range(0,len(raw),32))
    return f"static const uint8_t {name}_bits[]={{\n{data}\n}};\nconst lv_image_dsc_t {name}={{.header={{.magic=LV_IMAGE_HEADER_MAGIC,.cf=LV_COLOR_FORMAT_I1,.w={w},.h={h},.stride={stride}}},.data_size=sizeof({name}_bits),.data={name}_bits}};\n"
if __name__=="__main__":
    root=Path(__file__).resolve().parents[1]
    out=[("sol_workshop",workshop())]+[("sol_"+k,instrument(k)) for k in ["tape","radio","terminal","scope","robot"]]
    (root/"src/assets/solomon_art.c").write_text('#include "solomon_art.h"\n'+''.join(descriptor(n,im) for n,im in out))
    (root/"src/assets/solomon_art.h").write_text('#pragma once\n#include "lvgl/lvgl.h"\n'+''.join(f"extern const lv_image_dsc_t {n};\n" for n,_ in out))
    out[0][1].resize((1000,304),Image.Resampling.NEAREST).save(root/"design/workshop-preview.png")
