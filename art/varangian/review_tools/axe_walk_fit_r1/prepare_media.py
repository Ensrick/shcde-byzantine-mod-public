import json,math,io
from PIL import Image,ImageDraw
from common import *
x=json.loads((S/'manifest_b.json').read_text());r=json.loads((S/'render_receipt_b.json').read_text());assert x['candidate_sha256']==r['candidate_sha256']==sha(x['candidate']);banks=[];inputs={}
for view,row in r['views'].items():
    rgb=[];inputs[view]={};folder=M/'rgb_b'/view;folder.mkdir(parents=True,exist_ok=False)
    for f in range(61):
        p=M/'frames_b'/view/f'{f:03}.png';assert sha(p)==row['files'][p.name];im=Image.open(p).convert('RGBA');assert im.size==(320,384)
        bg=Image.new('RGBA',im.size,(183,190,196,255));bg.alpha_composite(im);im=bg.convert('RGB');rgb.append(im)
        q=folder/p.name;im.save(q);inputs[view][q.name]=sha(q)
    for start in range(0,61,20):
        stop=min(start+20,61);sheet=Image.new('RGB',(1280,math.ceil((stop-start)/4)*408),(225,228,230));draw=ImageDraw.Draw(sheet)
        for i,f in enumerate(range(start,stop)):
            col=i%4;line=i//4;sheet.paste(rgb[f],(col*320,line*408));draw.text((col*320+6,line*408+388),f'{view} / native frame{f:03} / {f/30:.3f}s',fill=(15,15,15))
        p=M/'banks_b'/view/f'{start:03}-{stop-1:03}.jpg';p.parent.mkdir(parents=True,exist_ok=True);assert not p.exists();sheet.save(p,quality=94,subsampling=0);banks.append(dict(path=str(p),sha256=sha(p),view=view,frames=[start,stop-1],native_tile=[320,384]))
record('media_inputs_b.json',dict(candidate_sha256=x['candidate_sha256'],inputs=inputs,banks=banks,inspected_native_frames_required=183));print('WALK_183_NATIVE_FRAMES_PACKAGED',flush=True)
