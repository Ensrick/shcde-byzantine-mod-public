"""Append all R77 banks to the frozen approved R72 atlas, retaining old pixels."""
import csv,hashlib,importlib.util,json,shutil
from pathlib import Path
import numpy as np
from PIL import Image
HERE=Path(__file__).resolve().parent;REPO=HERE.parents[2]
ROOT=Path('D:/CodexArtReviews/sentinel_game_ready_r77')
BASE=Path('D:/CodexArtReviews/sentinel_game_ready_r72/atlas/Sentinel/body_archer')
read=lambda p:json.loads(p.read_text(encoding='utf-8'))
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest().upper()
def write(p,d):p.write_text(json.dumps(d,indent=1)+'\n',encoding='utf-8')
def spec(block):
    if block in ('alert','relaxed'):return (49152 if block=='alert' else 49664),64
    kind,height=block.split('_');first=43008+{'level':0,'up':1,'down':2}[height]*2048
    return first+(456 if kind=='aim' else 464 if kind=='release' else 0),{'draw':57,'aim':1,'release':69}[kind]
BLOCKS=('draw_level','aim_level','release_level','draw_up','aim_up','release_up','draw_down','aim_down','release_down','alert','relaxed')
def main():
    assert sha(BASE/'manifest.json')=='52071CFFBA83C8AEC4282F7353D553AF0D9D1B85196E5BAD5BF949759C6CCD47','Frozen approved R72 atlas changed'
    dest=ROOT/'atlas/Sentinel/body_archer';assert not dest.exists(),'Preserve any earlier atlas';dest.mkdir(parents=True)
    for p in BASE.iterdir():
        if p.is_file():shutil.copy2(p,dest/p.name)
    baseline=read(ROOT/'installed_preserved/installed.json');installed=Path(baseline['game'])/'BepInEx/plugins/ByzantineUnits/units/Sentinel/body_archer'
    baseline_manifest=read(ROOT/'installed_preserved/units/Sentinel/body_archer/manifest.json')
    manifest=read(BASE/'manifest.json');old_rows=list(csv.DictReader((BASE/'frames.tsv').open(),delimiter='\t'))
    live_rows=list(csv.DictReader((installed/'frames.tsv').open(),delimiter='\t'));old_index={(int(r['slot']),int(r['alt'])):r for r in old_rows}
    assert len(old_rows)==34328 and len(live_rows)==25368
    assert all(old_index[(int(r['slot']),int(r['alt']))]==r for r in live_rows),'Installed pivots/rows changed in R72'
    for page in baseline_manifest['pages']:
        assert sha(BASE/page['name'])==page['sha256'] and sha(BASE/page['mask'])==page['maskSha256']
    combined=ROOT/'combined';combined.mkdir(exist_ok=True);source_contract=[]
    for pattern in range(1,8):
        for block in BLOCKS:
            folder=ROOT/f'pattern_{pattern}/finished'/block;man=read(folder/'frames.json');first,count=spec(block)
            assert len(man['frames'])==count*8 and man['render']['samples']==64
            assert read(folder/'clipping.json')==[],(pattern,block,'canvas clipping')
            for i,row in enumerate(man['frames']):
                assert row['phase']==i//8+1 and row['facing']==i%8 and not row['alt']
                assert int(row['slot'].split('-')[1])==first+i
                assert row['team_on_shadow_only']==0
                row['slot']=f'body_archer-{first+(pattern-1)*8192+i}'
                row['image']=str(folder/row['image']);row['mask']=str(folder/row['mask'])
            group=combined/f'pattern_{pattern}_{block}';group.mkdir(exist_ok=True);man['group']=group.name;write(group/'frames.json',man)
            source_contract.append({'pattern':pattern,'block':block,'frames':len(man['frames']),'source_sha256':man['frames'][0]['source']['sha256'],'manifest_sha256':sha(folder/'frames.json')})
    sp=importlib.util.spec_from_file_location('shared_atlas',REPO/'runtime/preview/tools/build_preview_assets.py');shared=importlib.util.module_from_spec(sp);sp.loader.exec_module(shared)
    new,_=shared.load_finished_frames(combined,None);keys=sorted(new);assert len(keys)==28504
    frames=[new[k] for k in keys]
    # Slots retain every native pose/facing; identical colour+mask crops can
    # share texture space without dropping a frame or changing its pivot.
    unique=[];aliases=[];seen={}
    for f in frames:
        key=(f['w'],f['h'],f['px'],f['py'],hashlib.sha256(f['colour'].tobytes()+f['mask'].tobytes()).digest())
        if key not in seen:seen[key]=len(unique);unique.append(f)
        index=seen[key];original=unique[index]
        assert np.array_equal(original['colour'],f['colour']) and np.array_equal(original['mask'],f['mask'])
        aliases.append(index)
    placement=shared.shelf_pack(unique,4096);count=max(p[0] for p in placement.values())+1
    heights=[0]*count
    for i,(page,x,y) in placement.items():heights[page]=max(heights[page],y+unique[i]['h'])
    colours=[np.zeros((h,4096,4),np.uint8) for h in heights];masks=[np.zeros_like(c) for c in colours]
    rows=[dict(r) for r in old_rows];offset=len(manifest['pages']);ppu=float(rows[0]['ppu']);assert abs(ppu-64/.85)<1e-6
    for i,key in enumerate(keys):
        _,slot,alt=key;assert not alt and (slot,0) not in old_index
        f=frames[i];page,x,y=placement[aliases[i]];w,h=f['w'],f['h']
        colours[page][y:y+h,x:x+w]=f['colour'];masks[page][y:y+h,x:x+w]=f['mask']
        rows.append(dict(slot=str(slot),alt='0',page=str(page+offset),x=str(x),y=str(heights[page]-y-h),w=str(w),h=str(h),pivot_x=f"{f['px']:.9g}",pivot_y=f"{f['py']:.9g}",ppu=f'{ppu:.9g}'))
    assert rows[:len(old_rows)]==old_rows
    for page,(colour,mask) in enumerate(zip(colours,masks)):
        number=page+offset;cp=dest/f'page{number}.png';mp=dest/f'page{number}_m.png'
        Image.fromarray(colour).save(cp);Image.fromarray(mask).save(mp)
        decoded_c=np.array(Image.open(cp));decoded_m=np.array(Image.open(mp))
        assert np.array_equal(decoded_c,colour) and np.array_equal(decoded_m,mask),'Atlas PNG round trip'
        # Verify every original finished crop, rather than merely the canvas hash.
        for i,f in enumerate(frames):
            pn,x,y=placement[aliases[i]]
            if pn!=page:continue
            w,h=f['w'],f['h'];assert np.array_equal(decoded_c[y:y+h,x:x+w],f['colour']) and np.array_equal(decoded_m[y:y+h,x:x+w],f['mask']),keys[i]
        manifest['pages'].append(dict(name=cp.name,mask=mp.name,width=4096,height=heights[page],sha256=sha(cp),maskSha256=sha(mp)))
    for page in manifest['pages'][:offset]:assert sha(dest/page['name'])==page['sha256'] and sha(dest/page['mask'])==page['maskSha256']
    rows.sort(key=lambda r:(int(r['slot']),int(r['alt'])))
    with (dest/'frames.tsv').open('w',newline='') as file:
        writer=csv.DictWriter(file,fieldnames=list(old_rows[0]),delimiter='\t',lineterminator='\n');writer.writeheader();writer.writerows(rows)
    manifest.update(frames=len(rows),normal=manifest['normal']+len(keys),framesSha256=sha(dest/'frames.tsv'))
    team=sum(int(np.count_nonzero(mask[:,:,0])) for mask in masks);manifest['teamMaskRedPixels']+=team
    if 'teamMaskRedPixelsPerSlot' in manifest:manifest['teamMaskRedPixelsPerSlot']+=sum(int(np.count_nonzero(f['mask'][:,:,0])) for f in frames)
    assert sum(manifest['framesFrom'].values())==len(old_rows)
    for s in source_contract:manifest['framesFrom'][f"r77_pattern_{s['pattern']}_{s['block']}"]=s['frames']
    assert sum(manifest['framesFrom'].values())==len(rows)
    contract={'draw_updates':57,'aim_updates_level':3,'aim_updates_tilted':24,'release_updates':69,'native_arrow_release_update':45,'shot_first':43008,'pattern_stride':8192,'height_stride':2048,'idle_phases':64,'idle_updates':320,'idle_loop_s':8,'max_slot':99327,'patterns':7,'facings':8,'size_factor':.85,'source_approval':'art/sentinel/review/chained_shots_r76/approval.json','live_acceptance':'pending author'}
    manifest['sentinelR77']=contract;write(dest/'manifest.json',manifest);write(dest/'sentinel_r77.json',contract)
    write(dest/'coverage.json',{'normal':manifest['normal'],'alternate':manifest['alternate'],'r77_dense_frames':len(keys),'banks':[{'pattern':i+1,'status':'complete'} for i in range(7)]})
    report={'manifest_sha256':sha(dest/'manifest.json'),'frames':len(rows),'new_dense_frames':len(keys),'unique_new_pixel_frames':len(unique),'identical_pixel_aliases':len(keys)-len(unique),'new_texture_pair_GiB':round(sum(4096*h*8 for h in heights)/1024**3,3),'total_texture_pair_GiB':round(sum(p['width']*p['height']*8 for p in manifest['pages'])/1024**3,3),'old_R72_rows_unchanged':len(old_rows),'installed_R70_rows_unchanged':len(live_rows),'old_pages_unchanged':offset,'all_new_crops_masks_roundtrip':True,'ppu':ppu,'max_slot':max(int(r['slot']) for r in rows),'sources':source_contract,'contract':contract,'author_game_acceptance':'pending'}
    write(ROOT/'pack_audit.json',report);write(HERE/'pack_audit.json',report);print(json.dumps({k:v for k,v in report.items() if k!='sources'}))
if __name__=='__main__':main()
