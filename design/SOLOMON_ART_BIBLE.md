# Art bible: a future that never happened

Solomon lives in a small electronics workshop on the edge of a quiet mountain town. It is a late-1980s imagined instrument, with no modern glass cards and no Japanese text. English nameplates, warm paper, black industrial outlines, patterned shading and chunky CRT silhouettes form its language.

## Characters and machines
Mugi is a small CRT-headed mechanic with a single antenna, two bright eyes, a chest panel and tiny boots. Mugi is never a generic assistant icon. In the workshop it stands between the terminal and the tape deck; during a run it operates the selected machine. The machine palette contains tape deck, antenna, oscilloscope, terminal and Mugi.

## Display constraints
Use strictly black and white artwork at 250 × 122. Status header occupies 21 pixels; the remaining 101 pixels are the workspace. Fixed scenic workshop uses 76 pixels plus three 25-pixel nameplates. All tap targets use high-contrast edges. The execution room reserves the left third for machine artwork and the right area for stage names, true user-reported percentage or stage fraction, and exit state. No rapid idle animation, continuous progress tweens, or gray antialiasing.

## Native artwork
`tools/solomon_art.py` is the original source for the actual bitmap assets. Solid silhouettes, stipple, tiny hardware details, truss roofs and squared-off instrument buttons are repeated throughout. The artwork is rendered into packed indexed LVGL image assets by the generator. The approved concept sheet is visual inspiration, not an imported raster background.
