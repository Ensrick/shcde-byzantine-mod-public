"""Compose actual source continuation beside one-gait reset; no altered pixels."""
from pathlib import Path
import json,hashlib
import numpy as np
from PIL import Image,ImageDraw
H=Path(__file__).resolve().parent;R=H.parents[3];P=H.parent/'sprite_pilot_r96'
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
new=json.loads((H/'_work/frames/walk/frames.json').read_text());old=json.loads((P/'_work/frames/walk/frames.json').read_text());oldreceipt=json.loads((P/'finish_receipt.json').read_text())
assert json.loads((H/'recipe_sources.json').read_text())['source']['sha256']==json.loads((P/'render_receipt.json').read_text())['source_sha256']
assert sha(H/'sprite_config.json')==sha(P/'sprite_config.json')
crop=json.loads((H/'finish_receipt.json').read_text())['fixed_crop_for_review_only'];cw,ch=crop[2]-crop[0],crop[3]-crop[1]
sheet=Image.new('RGB',(cw*4,(ch+28)*8),(56,57,60));draw=ImageDraw.Draw(sheet);pins=[]
for face in range(8):
    selections=[(H,new,f,False) for f in [30,31]]+[(P,old,8,True),(H,new,0,False)]
    for col,(folder,data,phase,prior) in enumerate(selections):
        f=next(x for x in data['frames'] if x['facing']==face and x['phase']==phase);root=folder/'_work/frames/walk';imagepath=root/f['image'];maskpath=root/(f['key']+'_m.png')
        if prior:
            assert f['native_sample_frame']==32
            record=next(x for x in oldreceipt['files'] if x['path']==imagepath.relative_to(R).as_posix())
            assert sha(imagepath)==record['sha256'] and sha(maskpath)==record['mask_sha256']
            pins.append({'source_native_frame':32,'facing':face,'image':imagepath.relative_to(R).as_posix(),'sha256':sha(imagepath),'mask_sha256':sha(maskpath)})
        else:assert f['native_sample_frame']==phase
        im=Image.open(imagepath).convert('RGBA').crop(crop);mask=np.asarray(Image.open(maskpath).convert('RGBA').crop(crop))[:,:,0:1].astype(float)/255;px=np.asarray(im).copy();rgb=px[:,:,:3].astype(float);rgb*=1-mask+mask*np.array([.78,.10,.08])[None,None,:];px[:,:,:3]=np.rint(np.clip(rgb,0,255)).astype('uint8');im=Image.fromarray(px)
        x=col*cw;y=face*(ch+28);sheet.paste(im,(x,y+24),im);draw.text((x+3,y+3),f'face {face}: '+['native30','native31','true native32','reset native0'][col],fill='white')
dest=H/'seam_source_vs_reset.png';assert not dest.exists();sheet.save(dest)
(H/'seam_media_receipt.json').write_text(json.dumps({'sheet':dest.name,'sha256':sha(dest),'native_views':32,'prior_r96_frame32_inputs':pins,'scope':'Exact prior native-frame32 images from same approved source/config compared with new native30/31 and reset0. Recolor/alpha composition/captions only; no model/image retouch or fresh physics.'},indent=2)+'\n')
print('R98 actual continuation versus reset seam sheet composed')
