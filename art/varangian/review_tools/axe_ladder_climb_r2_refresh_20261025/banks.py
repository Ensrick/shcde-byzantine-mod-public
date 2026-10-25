"""Expose completed native views for inspection while later views render."""
import json
import sys
from PIL import Image
from refresh import BASE, S, M, EXPECTED, sha
sys.dont_write_bytecode = True
sys.path.insert(0, str(BASE))
import common
common.M = M
from media_banks import make_banks
view = sys.argv[1]
assert view in ['game', 'quarter', 'side']
assert f'RIGHT_CARRY_RENDER {view} 144' in (S / 'render.log').read_text()
native = []
hashes = {}
for frame in range(145):
    p = M / 'frames' / view / f'{frame:03}.png'
    im = Image.open(p).convert('RGBA')
    assert im.size == (320, 320)
    bg = Image.new('RGBA', im.size, (183, 190, 196, 255))
    bg.alpha_composite(im)
    native.append(bg.convert('RGB'))
    hashes[p.name] = sha(p)
result = dict(candidate_sha256=EXPECTED, source_native_hashes=hashes,
              banks=make_banks(view, native), final_receipt_recheck_required=True)
(S / f'early_{view}_banks.json').write_text(json.dumps(result, indent=2) + '\n')
print('REFRESH_BANKS_READY', view)
