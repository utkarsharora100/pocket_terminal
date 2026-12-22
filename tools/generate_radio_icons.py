"""Rasterize Thornroot's original Moss-style SVGs for LVGL's RGB565 assets."""
from pathlib import Path
import subprocess
import tempfile

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
ICONS = ("radio", "capture", "archive", "toolkit", "wifi_audit", "bluetooth_audit")


def main():
    output = ['#include "assets.h"', '/* Generated from the SVGs in design/ by tools/generate_radio_icons.py. */']
    with tempfile.TemporaryDirectory() as temp:
        for name in ICONS:
            image_path = Path(temp) / (name + ".png")
            subprocess.run(["inkscape", str(ROOT / "design" / (name + ".svg")),
                            "--export-filename=" + str(image_path)], check=True, capture_output=True)
            with Image.open(image_path) as raw:
                image = raw.convert("L")
                assert image.size == (40, 28)
                data = [byte for pixel in image.getdata() for byte in ((255, 255) if pixel >= 150 else (0, 0))]
            values = ",\n".join(",".join(map(str, data[i:i + 64])) for i in range(0, len(data), 64))
            output.append(f"static const uint8_t {name}_data[]={{\n{values}\n}};")
            output.append(f"const lv_image_dsc_t moss_{name}={{.header={{.magic=LV_IMAGE_HEADER_MAGIC,"
                          f".cf=LV_COLOR_FORMAT_RGB565,.w=40,.h=28,.stride=80}},"
                          f".data_size=sizeof({name}_data),.data={name}_data}};")
    (ROOT / "src/assets/radio_icon.c").write_text("\n".join(output) + "\n")


if __name__ == "__main__":
    main()
