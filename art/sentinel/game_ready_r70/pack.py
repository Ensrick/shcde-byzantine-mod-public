"""Append dense melee banks; retain installed pages, legacy rows and 85% PPU."""
import argparse,csv,hashlib,importlib.util,json,shutil
from pathlib import Path
import numpy as np
from PIL import Image
HERE=Path(__file__).resolve().parent;REPO=HERE.parents[2]
read=lambda p:json.loads(p.read_text(encoding='utf-8'))
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest().upper()
def write(p,d):p.write_text(json.dumps(d,indent=1)+'\n',encoding='utf-8')
def main():
    ap=argparse.ArgumentParser();ap.add_argument('--root',type=Path,required=True);ap.add_argument('--baseline',type=Path,required=True)
    args=ap.parse_args();root=args.root;base=args.baseline;dest=root/'atlas/Sentinel/body_archer'
    assert not dest.exists(),'Use a fresh atlas directory';dest.mkdir(parents=True)
    for p in base.iterdir():
        if p.is_file():shutil.copy2(p,dest/p.name)
    contract=read(HERE/'playback_contract.json');combined=root/'combined';combined.mkdir(exist_ok=True)
    for bank in range(7):
        for action,spec in contract['actions'].items():
            folder=root/f'pattern_{bank+1}'/'finished'/action;manifest=read(folder/'frames.json')
            assert len(manifest['frames'])==spec['phases']*8
            for i,row in enumerate(manifest['frames']):
                assert row['phase']==i//8+1 and row['facing']==i%8 and not row['alt']
                assert row['source']['sha256']==spec['source_sha256']
                row['slot']=f"body_archer-{spec['first']+bank*2048+i}"
                row['image']=str(folder/row['image']);row['mask']=str(folder/row['mask'])
            group=combined/f'pattern_{bank+1}_{action}';group.mkdir(exist_ok=True);manifest['group']=group.name
            write(group/'frames.json',manifest)
    spec=importlib.util.spec_from_file_location('shared_atlas',REPO/'runtime/preview/tools/build_preview_assets.py')
    shared=importlib.util.module_from_spec(spec);spec.loader.exec_module(shared)
    new,_=shared.load_finished_frames(combined,None);keys=sorted(new);assert len(keys)==10304
    frames=[new[k] for k in keys];placement=shared.shelf_pack(frames,4096)
    count=max(p[0] for p in placement.values())+1;heights=[0]*count
    for i,(page,x,y) in placement.items():heights[page]=max(heights[page],y+frames[i]['h'])
    colours=[np.zeros((h,4096,4),np.uint8) for h in heights];masks=[np.zeros_like(c) for c in colours]
    rows=list(csv.DictReader((dest/'frames.tsv').open(),delimiter='\t'));old=[dict(r) for r in rows]
    manifest=read(dest/'manifest.json');offset=len(manifest['pages']);ppu=float(rows[0]['ppu'])
    assert len(rows)==15064 and abs(ppu-64/.85)<1e-6
    existing={(int(r['slot']),int(r['alt'])) for r in rows}
    for i,key in enumerate(keys):
        _,slot,alt=key;assert not alt and (slot,0) not in existing
        f=frames[i];page,x,y=placement[i];w,h=f['w'],f['h']
        colours[page][y:y+h,x:x+w]=f['colour'];masks[page][y:y+h,x:x+w]=f['mask']
        rows.append(dict(slot=str(slot),alt='0',page=str(page+offset),x=str(x),y=str(heights[page]-y-h),w=str(w),h=str(h),
            pivot_x=f"{f['px']:.9g}",pivot_y=f"{f['py']:.9g}",ppu=f'{ppu:.9g}'))
    for page,(colour,mask) in enumerate(zip(colours,masks)):
        number=page+offset;Image.fromarray(colour).save(dest/f'page{number}.png');Image.fromarray(mask).save(dest/f'page{number}_m.png')
        manifest['pages'].append(dict(name=f'page{number}.png',mask=f'page{number}_m.png',width=4096,height=heights[page],sha256=sha(dest/f'page{number}.png'),maskSha256=sha(dest/f'page{number}_m.png')))
    saved_c=[np.array(Image.open(dest/f'page{p+offset}.png')) for p in range(count)]
    saved_m=[np.array(Image.open(dest/f'page{p+offset}_m.png')) for p in range(count)]
    for i,f in enumerate(frames):
        page,x,y=placement[i];w,h=f['w'],f['h']
        assert np.array_equal(saved_c[page][y:y+h,x:x+w],f['colour']) and np.array_equal(saved_m[page][y:y+h,x:x+w],f['mask']),keys[i]
    assert rows[:len(old)]==old
    for page in manifest['pages'][:offset]:assert sha(dest/page['name'])==page['sha256'] and sha(dest/page['mask'])==page['maskSha256']
    rows.sort(key=lambda r:(int(r['slot']),int(r['alt'])))
    with (dest/'frames.tsv').open('w',newline='') as file:
        writer=csv.DictWriter(file,fieldnames=list(old[0]),delimiter='\t',lineterminator='\n');writer.writeheader();writer.writerows(rows)
    manifest.update(frames=len(rows),normal=13272+10304,alternate=1792,framesSha256=sha(dest/'frames.tsv'))
    added_team_pixels=sum(int(np.count_nonzero(mask[:,:,0])) for mask in masks)
    manifest['teamMaskRedPixels']+=added_team_pixels
    if 'teamMaskRedPixelsPerSlot' in manifest:manifest['teamMaskRedPixelsPerSlot']+=added_team_pixels
    origins=manifest['framesFrom']
    assert sum(origins.values())==len(old),'Baseline frame origins must match retained rows'
    for bank in range(1,8):
        for action,spec in contract['actions'].items():origins[f'r70_pattern_{bank}_dense_{action}']=spec['phases']*8
    assert sum(origins.values())==len(rows)
    manifest['sentinelR70']={'pose_hz':40,'chop_frames':64,'sweep_frames':88,'join_frames_each':16,'paired_cycle_s':4.6,
       'size_factor':.85,'bank_first':14336,'bank_stride':2048,'max_slot':28095,'patterns':7,
       'baseline_manifest_sha256':sha(base/'manifest.json'),'old_pages_preserved':offset,'legacy_rows_unchanged':len(old),'live_acceptance':'pending author in-game review'}
    write(dest/'manifest.json',manifest);write(dest/'sentinel_r70.json',manifest['sentinelR70'])
    freeze=read(root/'review_inputs.json');write(dest/'export_inputs.json',{'unit':'Sentinel','file':'body_archer',**freeze})
    write(dest/'coverage.json',{'normal':23576,'alternate':1792,'dense_frames':10304,'banks':[{'pattern':i+1,'status':'complete'} for i in range(7)]})
    audit={'normal':23576,'alternate':1792,'new_dense_frames':10304,'max_slot':28095,'all_new_crops_roundtrip':True,
       'old_pages_identical':True,'old_rows_pivots_ppu_identical':True,'sprite_scale':.85,'manifest_sha256':sha(dest/'manifest.json'),'live_acceptance':'pending author'}
    write(root/'pack_audit.json',audit);print(json.dumps(audit))
if __name__=='__main__':main()
