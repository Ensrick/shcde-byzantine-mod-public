# Builds the decoder self-check PNG: 5x5 RGBA8, one scanline per PNG filter type (0..4),
# asymmetric values, alpha 0 with nonzero colour, and wraparound arithmetic.
import struct, zlib, random, io
from PIL import Image
W, H = 8, 6
rnd = random.Random(1331)
rows = [[(rnd.randrange(256) if (i // 4) % 3 == 0 else (37 * y + 11 * i) % 256) for i in range(W * 4)] for y in range(H)]
rows[0][3] = 0; rows[0][0:3] = [200, 17, 99]      # transparent pixel keeps its colour
rows[4][-1] = 255
def paeth(a, b, c):
    p = a + b - c; pa, pb, pc = abs(p - a), abs(p - b), abs(p - c)
    return a if pa <= pb and pa <= pc else (b if pb <= pc else c)
raw = bytearray(); prev = [0] * (W * 4)
for y, (ft, row) in enumerate(zip([0, 1, 2, 3, 4, 4], rows)):
    out = []
    for i, x in enumerate(row):
        a = row[i - 4] if i >= 4 else 0; b = prev[i]; c = prev[i - 4] if i >= 4 else 0
        pred = [0, a, b, (a + b) // 2, paeth(a, b, c)][ft]
        out.append((x - pred) & 255)
    raw += bytes([ft]) + bytes(out); prev = row
def chunk(t, d): return struct.pack('>I', len(d)) + t + d + struct.pack('>I', zlib.crc32(t + d) & 0xffffffff)
png = b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', struct.pack('>IIBBBBB', W, H, 8, 6, 0, 0, 0)) + chunk(b'IDAT', zlib.compress(bytes(raw), 9)) + chunk(b'IEND', b'')
im = Image.open(io.BytesIO(png)); im.load()
assert im.mode == 'RGBA' and im.size == (W, H)
assert im.tobytes() == bytes(sum(rows, [])), 'PIL disagrees with the intended pixels'
flipped = im.transpose(Image.FLIP_TOP_BOTTOM).tobytes()
print(len(png), 'bytes; deflate BTYPE', (png[0x29+2] >> 1) & 3)
print('PNG:', ', '.join(str(b) for b in png))
print('UNITY_ORDER_RGBA:', ', '.join(str(b) for b in flipped))
