"""Inspect completed game/side banks while the other quarter renders."""
import json
from PIL import Image
from common import *
from media_banks import make_banks
x=json.loads((S/'manifest.json').read_text());r=json.loads((S/'render_receipt.json').read_text())
assert x['candidate_sha256']==r['candidate_sha256']==sha(x['candidate'])
banks=[]
for view in ['game','side']:
    images=[]
    for f in range(145):
        p=M/'frames'/view/f'{f:03}.png';assert sha(p)==r['files'][view][p.name]
        im=Image.open(p).convert('RGBA');bg=Image.new('RGBA',im.size,(183,190,196,255));bg.alpha_composite(im);images.append(bg.convert('RGB'))
    banks+=make_banks(view,images)
record('early_bank_receipt.json',dict(candidate_sha256=x['candidate_sha256'],banks=banks,native_frames=290))
print('GAME_SIDE_BANKS_READY',len(banks))
