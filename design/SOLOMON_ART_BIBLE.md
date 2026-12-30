# Art bible: a future that never happened

Solomon lives in a small electronics workshop on the edge of a quiet mountain town. It is a late-1980s imagined instrument, with no modern glass cards and no Japanese text. English nameplates, warm paper, black industrial outlines, patterned shading and chunky CRT silhouettes form its language.

## Characters and machines
Mugi is a small CRT-headed mechanic with a single antenna, two bright eyes, a chest panel and tiny boots. Mugi is never a generic assistant icon. In the workshop it stands between the terminal and the tape deck; during a run it operates the selected machine. The machine palette contains tape deck, antenna, oscilloscope, terminal and Mugi.

## Display constraints
Use strictly black and white artwork at 250 × 122. Status header occupies 21 pixels; the remaining 101 pixels are the workspace. Fixed scenic workshop uses 76 pixels plus three 25-pixel nameplates. All tap targets use high-contrast edges. The execution room reserves the left third for machine artwork and the right area for stage names, true user-reported percentage or stage fraction, and exit state. No rapid idle animation, continuous progress tweens, or gray antialiasing.

## Native artwork
`tools/solomon_art.py` is the original source for the actual bitmap assets. Solid silhouettes, stipple, tiny hardware details, truss roofs and squared-off instrument buttons are repeated throughout. The artwork is rendered into packed indexed LVGL image assets by the generator. The approved concept sheet is visual inspiration, not an imported raster background.

## Library collection, edition 2

The original art library contains 103 independently composed 88×72 scenes/glyph plates: 26 mechanical instruments, 25 workshop tools/objects, 20 Mugi character poses, 16 countryside/industrial locations and 16 status symbols. Each has a packed 24×20 rack thumbnail. Select any of the illustrations from the website's categorized, searchable gallery. The selected image and associated activity sequence become part of the immutable script revision.

Four wider 250×76 establishing shots set the workshop at dawn, day, dusk and night according to the device clock. The workshop persists while the user rests; do not continually redraw it to move the sun.

There are 14 distinct event animations, each with three independently drawn 24×24 frames: reel, signal, trace, cursor, fan, transfer, charge, scan, working, success, error, stop, print and pulse. An actual stage/state change starts the correct sequence, with at most two further image changes 1.2 seconds apart. Do not animate every log line or timer tick. The browser preview may loop independently.

Three original printable-ASCII bitmap faces support the interface: Label (compact nameplates), Console (fixed-width keyboard/terminal), and Sign (bold workshop lettering). Font glyphs are hand-authored in a 5×7 grid and transformed into the three purpose-specific native bitmap faces. English lettering remains the rule. A fallback font supplies non-ASCII symbols where required.

Regenerate the native collection with `python3 tools/solomon_collection.py` and fonts with `python3 tools/solomon_fonts.py` (Pillow required on the development machine only). The PNG review sheets are included beside this art bible.
