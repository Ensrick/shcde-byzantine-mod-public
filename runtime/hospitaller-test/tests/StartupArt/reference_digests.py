"""Independent reference for the Hospitaller 0.1.3.3 decoder checks.

    py -3 reference_digests.py <installed HospitallerTest/art folder> <out.json>

Decodes every page_*.png with Pillow, flips it to Unity's bottom-up row order and records the SHA-256 of
the RGBA32 and ARGB32 byte layouts. StartupArtChecks compares the managed decoder's output against these.
"""
import hashlib, json, pathlib, sys
from PIL import Image

art, out = pathlib.Path(sys.argv[1]), pathlib.Path(sys.argv[2])
rows = {}
for path in sorted(art.glob('page_*.png')):
    with Image.open(path) as im:
        im.load()
        if im.mode != 'RGBA':
            raise SystemExit(f'{path.name}: mode {im.mode}, expected RGBA')
        rgba = im.transpose(Image.FLIP_TOP_BOTTOM).tobytes()
        argb = bytearray(len(rgba))  # Pillow has no ARGB packer: rotate the channels by slicing
        argb[0::4], argb[1::4], argb[2::4], argb[3::4] = rgba[3::4], rgba[0::4], rgba[1::4], rgba[2::4]
        rows[path.name] = {'width': im.width, 'height': im.height,
                           'rgba': hashlib.sha256(rgba).hexdigest(), 'argb': hashlib.sha256(argb).hexdigest()}
out.write_text(json.dumps({'decoder': f'Pillow {Image.__version__}', 'files': rows}, indent=1) + '\n', encoding='utf-8')
print(f'{len(rows)} reference digests written with Pillow {Image.__version__}')
