"""UI transport test only: provide a known pixel pattern, not a browser."""
import os
import pathlib
import sys
assert sys.argv[1:] == ["web","--stdin"]
args=sys.stdin.buffer.read().split(b"\0")
assert args[:2]==[b"full",b"navigate"]
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]/"services"))
from browser_geometry import PAGE_WIDTH,PAGE_HEIGHT
frame=bytearray(b"\xff"*(PAGE_WIDTH*PAGE_HEIGHT*2))
# A solid black rectangle at known screen coordinates.
for y in range(10,30):
    for x in range(10,50):
        index=2*(y*PAGE_WIDTH+x)
        frame[index:index+2]=b"\0\0"
(pathlib.Path(os.environ["MOSS_STATE"])/"page.rgb").write_bytes(frame)
