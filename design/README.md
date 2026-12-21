# Moss Mayhem launcher artwork

`moss-home.svg` is the proposed home screen at the native 250 × 122 resolution of the monochrome display. The icons are original vector drawings: circuit acorn, music mushroom, chat sprout, leaf and quill, woodland compass, and terminal stump. The status bar uses a matching forest sprite.

The lettering is outlined from [Patrick Hand Regular](https://github.com/google/fonts/tree/main/ofl/patrickhand), distributed under the [SIL Open Font License](https://github.com/google/fonts/blob/main/ofl/patrickhand/OFL.txt). The SVG does not depend on an installed font to render.

This is a design asset, not the LVGL runtime. For implementation, use reusable LVGL icon components with native-resolution monochrome assets derived from the vectors, and convert the original font to a subsetted LVGL font. Validate readability, refresh behavior, and touch targets on the physical panel. The status information in the artwork is illustrative.
