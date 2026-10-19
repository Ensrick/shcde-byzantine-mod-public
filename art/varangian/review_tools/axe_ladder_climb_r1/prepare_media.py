"""Build complete native chronological banks and lossless RGB video inputs."""
import json,math
from PIL import Image,ImageDraw
from common import *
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
    bankdir=M/'banks'/view;bankdir.mkdir(parents=True,exist_ok=True)
    for start in range(0,145,20):
        end=min(start+20,145);sheet=Image.new('RGB',(1280,math.ceil((end-start)/4)*344),(225,228,230));d=ImageDraw.Draw(sheet)
        for i,f in enumerate(range(start,end)):
            col=i%4;row=i//4;sheet.paste(native[f],(col*320,row*344));d.text((col*320+6,row*344+324),f'{view} / native frame {f:03} / {f/30:.3f}s',fill=(15,15,15))
        q=bankdir/f'{start:03}-{end-1:03}.jpg';assert not q.exists();sheet.save(q,quality=94,subsampling=0)
        banks.append(dict(view=view,path=str(q),sha256=sha(q),frames=[start,end-1],native_tile_pixels=320))
    records[view]=out
record('media_inputs.json',dict(candidate_sha256=x['candidate_sha256'],rgb_inputs=records,banks=banks,composite_background=[183,190,196],all_native_frames=435))
print('ALL435_NATIVE_FRAMES_PACKAGED_IN24_BANKS')
