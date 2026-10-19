"""Build complete native chronological banks and lossless RGB video inputs."""
import json,math
from PIL import Image,ImageDraw
from common import *
from media_banks import make_banks
x=json.loads((S/'manifest.json').read_text());r=json.loads((S/'selected_render_receipt.json').read_text())
assert x['candidate_sha256']==r['candidate_sha256']==sha(x['candidate'])
records={};banks=[]
for view,files in r['files'].items():
    assert len(files)==145
    inputs=M/'rgb'/view;inputs.mkdir(parents=True,exist_ok=True)
    native=[];out={}
    for f in range(145):
        p=M/'frames'/r['folders'][view]/f'{f:03}.png';assert sha(p)==files[p.name]
        im=Image.open(p).convert('RGBA');assert im.size==(320,320)
        bg=Image.new('RGBA',im.size,(183,190,196,255));bg.alpha_composite(im);rgb=bg.convert('RGB')
        q=inputs/p.name;assert not q.exists();rgb.save(q);out[q.name]=sha(q);native.append(rgb)
    banks+=make_banks(view,native)
    records[view]=out
record('media_inputs.json',dict(candidate_sha256=x['candidate_sha256'],rgb_inputs=records,banks=banks,composite_background=[183,190,196],all_native_frames=435))
print('ALL435_NATIVE_FRAMES_PACKAGED_IN24_BANKS')
