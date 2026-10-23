"""Finish with the existing native shadow/mask recipe, pack exact cropped pixels."""
from pathlib import Path
from types import SimpleNamespace
import argparse,hashlib,json,sys,time
import numpy as np
from PIL import Image
H=Path(__file__).resolve().parent;R=H.parents[3];sys.path[:0]=[str(R/'art/hoplite/sprites'),str(H.parent/'r115')]
from cpu_guard import bound_current_process
bound_current_process()
import finish_sprites as fs
sys.path.insert(0,str(H))
from fast_shadow import shadow_coverage
fs.shadow_coverage=shadow_coverage
p=argparse.ArgumentParser();p.add_argument('--raw',required=True);p.add_argument('--out',required=True);p.add_argument('--pilot',action='store_true');a=p.parse_args()
raw=Path(a.raw).resolve();out=Path(a.out).resolve();out.mkdir(parents=True,exist_ok=True);assert not (out/'receipt.json').exists()
read=lambda p:json.loads(p.read_text(encoding='utf8'));sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
manifest=read(raw/'frames.json');assert bool(manifest['partial'])==a.pilot
finished=raw.parent.parent/'finished'/raw.name
clipped=fs.finish_group(SimpleNamespace(raw=raw.parent,out=finished.parent,body_finish=False),raw.name);assert not clipped,clipped
man=read(finished/'frames.json');rows=[];pages=[];page=Image.new('RGBA',(2048,2048));mask=Image.new('RGBA',(2048,2048));x=y=2;rowh=0;index=0
def flush():
    global page,mask,index
    height=min(2048,2**max(1,(y+rowh+3).bit_length()));dest=out/f'page{index}.png';mdest=out/f'page{index}_m.png';assert not dest.exists() and not mdest.exists()
    page.crop((0,0,2048,height)).save(dest);mask.crop((0,0,2048,height)).save(mdest)
    pages.append({'page':index,'width':2048,'height':height,'image_sha256':sha(dest),'mask_sha256':sha(mdest)})
    index+=1;page=Image.new('RGBA',(2048,2048));mask=Image.new('RGBA',(2048,2048))
for f in man['frames']:
    image=Image.open(finished/f['image']).convert('RGBA');m=Image.open(finished/f['mask']).convert('RGBA');alpha=np.array(image.getchannel('A'));assert np.array_equal(alpha,np.array(m.getchannel('A')))
    assert f['raw_mask_alpha_max_diff']<=1 and f['team_on_shadow_only']==0 and f['shadow_only_pixels']>0
    bx=image.getchannel('A').getbbox();box=(max(0,bx[0]-2),max(0,bx[1]-2),min(image.width,bx[2]+2),min(image.height,bx[3]+2));image=image.crop(box);m=m.crop(box);w,h=image.size
    if x+w+2>2048:x=2;y+=rowh+2;rowh=0
    if y+h+2>2048:flush();x=y=2;rowh=0
    page.paste(image,(x,y));mask.paste(m,(x,y));px,py=man['camera']['pivot_px_top_left'];pivotx=(px-box[0])/w;pivoty=(box[3]-py)/h
    rows.append({'slot':f['phase']*8+f['facing'],'page':index,'x':x,'top_y':y,'w':w,'h':h,'px':pivotx,'py':pivoty,'ppu':64,'image':f['image'],'mask':f['mask'],'crop':box})
    x+=w+2;rowh=max(rowh,h)
flush()
decoded={}
for row in rows:
    for label,suffix in [('image',''),('mask','_m')]:
        key=(row['page'],suffix)
        if key not in decoded:
            with Image.open(out/f'page{row["page"]}{suffix}.png') as p:decoded[key]=p.copy()
        actual=decoded[key].crop((row['x'],row['top_y'],row['x']+row['w'],row['top_y']+row['h']))
        with Image.open(finished/row[label]) as source:assert np.array_equal(np.array(actual),np.array(source.crop(row['crop'])))
for p in decoded.values():p.close()
header='slot\talt\tpage\tx\ty\tw\th\tpivot_x\tpivot_y\tppu'
table=[header]+['\t'.join(map(str,[r['slot'],0,r['page'],r['x'],pages[r['page']]['height']-r['top_y']-r['h'],r['w'],r['h'],format(r['px'],'.9g'),format(r['py'],'.9g'),64])) for r in rows]
(out/'frames.tsv').write_text('\n'.join(table)+'\n',encoding='utf8')
receipt={'source':manifest['source'],'source_scene_unchanged':manifest['source_scene_unchanged'],'original_actions_unchanged':manifest['original_actions_unchanged'],
         'raw_manifest_sha256':sha(raw/'frames.json'),'source_fists_unchanged':manifest['original_fist_coordinates_unchanged'],'frames':len(rows),'pages':pages,
         'all_crop_pixels_readback_exact':True,'all_mask_alpha_exact':True,'all_eight_facings':True,'no_team_on_shadow':True,'body_finish':False,
         'native_snapshot_error_m':manifest['snapshot_maximum_error_m'],'partial':a.pilot}
(out/'receipt.json').write_text(json.dumps(receipt,indent=2)+'\n',encoding='utf8')
print('PACKED',out.name,len(rows),'frames',len(pages),'pages; exact pixel readback',flush=True)
# Only this completed producer's regenerable full-frame intermediates. Keep
# recipes, manifests, logs and final cropped assets; no other output is swept.
for folder in [raw,finished]:
    for path in folder.iterdir():
        if path.is_file() and path.suffix in ['.png','.npz','.npy']:path.unlink()
