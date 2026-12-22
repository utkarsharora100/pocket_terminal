"""Original vector status sprite frames to LVGL."""
from pathlib import Path
from PIL import Image
import subprocess,tempfile
shapes={
"sprite_idle":'<path d="M4 11Q3 7 8 6Q4 3 3 2Q8 1 10 6Q11 0 15 1Q16 4 12 6Q18 7 18 13Q17 18 11 18Q4 18 4 11Z"/><circle cx="8" cy="11" r="1" fill="black"/><circle cx="14" cy="11" r="1" fill="black"/><path d="M9 14Q11 16 14 14"/>',
"sprite_awake":'<path d="M4 10Q3 6 8 5Q3 2 3 0Q8 0 10 5Q11 0 16 1Q16 4 12 5Q19 7 18 12Q17 17 11 17Q4 17 4 10Z"/><circle cx="8" cy="10" r="1.2" fill="black"/><circle cx="14" cy="10" r="1.2" fill="black"/><circle cx="11" cy="14" r="1.5"/>',
"sprite_wink":'<path d="M4 11Q3 7 8 6Q4 3 3 2Q8 1 10 6Q11 0 15 1Q16 4 12 6Q18 7 18 13Q17 18 11 18Q4 18 4 11Z"/><path d="M6 11L8 10L10 11"/><circle cx="14" cy="11" r="1" fill="black"/><path d="M9 14Q11 16 14 14"/>',
}
out=['#include "assets.h"']
design=Path("design");design.mkdir(exist_ok=True)
with tempfile.TemporaryDirectory() as td:
    for name,shape in shapes.items():
        w,h=(20,19) if name.startswith("sprite") else (64,48)
        svg=f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}"><rect width="{w}" height="{h}" fill="white"/><g fill="none" stroke="black" stroke-width="1.2" stroke-linejoin="round" stroke-linecap="round">{shape}</g></svg>'
        source=design/(name+".svg");source.write_text(svg+"\n")
        png=Path(td)/"m.png";subprocess.run(["inkscape",str(source),"--export-filename="+str(png)],check=True,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
        im=Image.open(png).convert("L");data=[v for p in im.getdata() for v in ([255,255] if p>=150 else [0,0])]
        data=",\n".join(",".join(map(str,data[i:i+64])) for i in range(0,len(data),64))
        out.extend([f"static const uint8_t {name}_data[]={{"+data+"};",f"const lv_image_dsc_t moss_{name}={{.header={{.magic=LV_IMAGE_HEADER_MAGIC,.cf=LV_COLOR_FORMAT_RGB565,.w={w},.h={h},.stride={w*2}}},.data_size=sizeof({name}_data),.data={name}_data}};"])
Path("src/assets/moods.c").write_text("\n".join(out)+"\n")
header=Path("src/assets/assets.h");s=header.read_text();missing=["extern const lv_image_dsc_t moss_"+n+";" for n in shapes if "moss_"+n+";" not in s]
if missing:header.write_text(s.replace("#endif","\n".join(missing)+"\n#endif"))
