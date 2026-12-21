"""Original vector status sprite frames and woodland music illustrations to LVGL."""
from pathlib import Path
from PIL import Image
import subprocess,tempfile
shapes={
"sprite_idle":'<path d="M4 11Q3 7 8 6Q4 3 3 2Q8 1 10 6Q11 0 15 1Q16 4 12 6Q18 7 18 13Q17 18 11 18Q4 18 4 11Z"/><circle cx="8" cy="11" r="1" fill="black"/><circle cx="14" cy="11" r="1" fill="black"/><path d="M9 14Q11 16 14 14"/>',
"sprite_awake":'<path d="M4 10Q3 6 8 5Q3 2 3 0Q8 0 10 5Q11 0 16 1Q16 4 12 5Q19 7 18 12Q17 17 11 17Q4 17 4 10Z"/><circle cx="8" cy="10" r="1.2" fill="black"/><circle cx="14" cy="10" r="1.2" fill="black"/><circle cx="11" cy="14" r="1.5"/>',
"sprite_wink":'<path d="M4 11Q3 7 8 6Q4 3 3 2Q8 1 10 6Q11 0 15 1Q16 4 12 6Q18 7 18 13Q17 18 11 18Q4 18 4 11Z"/><path d="M6 11L8 10L10 11"/><circle cx="14" cy="11" r="1" fill="black"/><path d="M9 14Q11 16 14 14"/>',
"forest":'<path d="M15 30V41M48 32V42"/><path d="M15 4L23 17H20L27 30H3L10 17H7Z" fill="white"/><path d="M48 11L54 20H52L60 32H36L44 20H42Z" fill="white"/><path d="M32 34V42H35V34M27 34Q28 27 33.5 27Q39 27 40 34Z" fill="white"/><path d="M2 42Q16 40 29 42Q43 44 62 41M5 46H10M52 46H58"/>' ,
"rain":'<path d="M8 18Q3 10 13 9Q18 1 29 8Q41 3 46 13Q57 12 56 20H8Z"/><path d="M12 25L7 33M26 25L21 33M40 25L35 33M54 25L49 33M18 35L13 42M46 35L41 42M2 45Q31 39 64 45"/>',
"moon":'<path d="M40 4Q20 9 30 24Q40 37 55 22Q51 42 32 39Q12 37 14 19Q16 5 40 4Z" fill="black"/><path d="M54 5V15M49 10H59M7 2V12M2 7H12M1 45Q30 38 64 45"/>'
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
