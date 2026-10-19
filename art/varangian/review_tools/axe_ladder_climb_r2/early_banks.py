"""Review a completed view while later views render; validate again at packaging."""
import json,sys
from PIL import Image
from common import *
from media_banks import make_banks
view=sys.argv[1];assert view in ['game','quarter','side']
x=json.loads((S/'manifest.json').read_text());assert sha(x['candidate'])==x['candidate_sha256']
assert f'RIGHT_CARRY_RENDER {view} 144' in (S/'render.log').read_text()
images=[];hashes={}
for f in range(145):
    p=M/'frames'/view/f'{f:03}.png';im=Image.open(p).convert('RGBA');assert im.size==(320,320)
    bg=Image.new('RGBA',im.size,(183,190,196,255));bg.alpha_composite(im);images.append(bg.convert('RGB'));hashes[p.name]=sha(p)
record('early_'+view+'_banks.json',dict(candidate_sha256=x['candidate_sha256'],render_script_sha256=sha(H/'render.py'),source_native_hashes=hashes,banks=make_banks(view,images),requires_final_selected_render_hash_verification=True))
print('COMPLETED_VIEW_BANKS_READY',view)
