"""Native atlas finishing: original pixels, geometric shadow, shader RG mask."""
import argparse,json,hashlib,sys
from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw,ImageFont
O=Path(__file__).resolve().parent;R=O.parents[3]
sys.path.insert(0,str(R/'art/hoplite/sprites'))
from export_support import shadow_coverage
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
ap=argparse.ArgumentParser();ap.add_argument('block');ap.add_argument('--smoke',action='store_true');args=ap.parse_args()
src=O/'_work'/('smoke' if args.smoke else 'raw')/args.block;out=O/'_work'/('smoke_finished' if args.smoke else 'finished')/args.block;out.mkdir(parents=True,exist_ok=True)
receipt=json.loads((src/'frames.json').read_bytes());cfg=json.loads((O/'inputs.json').read_bytes())['config'];records=[]
W,H=receipt['camera']['canvas'];py=receipt['camera']['pivot_px_top_left'][1]
green=np.broadcast_to(np.clip(np.rint(cfg['mask']['green_intercept']+cfg['mask']['green_slope_per_px']*(np.arange(H)[:,None]-py)),0,255).astype('uint8'),(H,W))
for row in receipt['frames']:
    geometry=np.load(src/row['shadow_geometry']);coverage=shadow_coverage(geometry['points'],geometry['triangles'],(W,H),cfg['shadow']['supersample'])
    shadow=Image.new('RGBA',(W,H));shadow.putalpha(coverage.point(lambda v:round(v*cfg['shadow']['alpha']/255)))
    images={};body={};teams=0
    for layer in ('lower','upper'):
        for n in (layer,layer+'_id'):assert sha(src/row['images'][n]['path'])==row['images'][n]['sha256'],(row['key'],n)
        image=Image.open(src/row['images'][layer]['path']).convert('RGBA');raw=Image.open(src/row['images'][layer+'_id']['path']).convert('RGBA');original=np.asarray(image).copy()
        assert image.size==raw.size==(W,H)
        combined=Image.alpha_composite(shadow,image) if layer=='lower' else image
        a=np.asarray(combined.getchannel('A'));before=np.asarray(image.getchannel('A'))
        rgb=np.zeros((H,W,4),dtype='uint8');rgb[:,:,0]=np.rint(np.asarray(raw.getchannel('R'))*before.astype(float)/np.maximum(a,1)).clip(0,255).astype('uint8');rgb[:,:,1]=green;rgb[:,:,3]=a;rgb[a==0]=0
        assert not np.any(rgb[:,:,0][before==0]),'Team color leaked onto shadow'
        teams+=int((rgb[:,:,0]>128).sum());bounds=combined.getbbox();assert bounds and bounds[0]>0 and bounds[1]>0 and bounds[2]<W and bounds[3]<H
        name=row['key']+'_'+layer+'.png';mask=row['key']+'_'+layer+'_m.png';combined.save(out/name);Image.fromarray(rgb).save(out/mask)
        body[layer]=combined;images[layer]=dict(path=name,sha256=sha(out/name),mask=mask,mask_sha256=sha(out/mask),bounds=list(bounds),team_pixels=int((rgb[:,:,0]>128).sum()))
        assert np.array_equal(np.asarray(combined)[before==255],original[before==255]),'Opaque body pixels changed while adding shadow'
    assert teams>0,('Team selection empty',row['key'])
    composite=Image.alpha_composite(body['lower'],body['upper']);composite.save(out/(row['key']+'_composite.png'))
    records.append(dict(row,images=images,shadow_only_pixels=int(((np.asarray(coverage)>0)&(np.asarray(Image.open(src/row['images']['lower']['path']).getchannel('A'))==0)).sum())))
    if len(records)%32==0:print('FINISH PROGRESS',args.block,len(records),'/',len(receipt['frames']),flush=True)
finished=dict(receipt,raw_receipt_sha256=sha(src/'frames.json'),finish_sha256=sha(Path(__file__)),frames=records,finish='Geometric 3x projected silhouette, alpha149; original opaque beauty RGB exact; masks derived from 3D emission IDs; no outline/AI painting')
(out/'frames.json').write_text(json.dumps(finished,indent=2)+'\n')
if args.smoke:
    sheet=Image.new('RGB',(8*270,2*290),(44,42,38));d=ImageDraw.Draw(sheet)
    for row in records:
        image=Image.open(out/(row['key']+'_composite.png')).convert('RGBA');b=image.getbbox();crop=image.crop(b)
        f=row['horse_facing'];sheet.paste(crop,(f*270+(270-crop.width)//2,25+max(0,240-crop.height)),crop)
        large=crop.resize((crop.width*2,crop.height*2),Image.Resampling.NEAREST);large.thumbnail((262,262),Image.Resampling.NEAREST);sheet.paste(large,(f*270+(270-large.width)//2,315+max(0,240-large.height)),large)
        d.text((f*270+12,8),f'Facing {f} / native pixels',fill='white');d.text((f*270+12,298),'Nearest-neighbour detail',fill='white')
    sheet.save(O/(args.block+'_native_eight_facings.jpg'),quality=94)
print('FINISHED',args.block,len(records),'facing/phase records; masks and shadows checked')
