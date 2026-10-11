"""Replace existing R82 corrected dig banks to the exact captured installed atlas."""
import csv,hashlib,importlib.util,json,shutil,argparse
from pathlib import Path
import numpy as np
from PIL import Image
HERE=Path(__file__).resolve().parent;REPO=HERE.parents[2]
parser=argparse.ArgumentParser();parser.add_argument('--out',type=Path,required=True);args=parser.parse_args()
ROOT=args.out.resolve()
read=lambda p:json.loads(p.read_text(encoding='utf-8'))
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest().lower()
baseline=read(ROOT/'baseline/baseline.json')
BASE=Path(baseline['game'])/'BepInEx/plugins/ByzantineUnits/units/Sentinel/body_archer'
def write(p,d):p.write_text(json.dumps(d,indent=1)+'\n',encoding='utf-8')
BLOCKS=('dig',)
def spec(block):return 29952,64
def main():
    assert sha(BASE/'manifest.json')==baseline['atlas_sha256'] and sha(BASE/'frames.tsv')==baseline['frames_sha256'],'Installed baseline advanced'
    dest=ROOT/'atlas/Sentinel/body_archer';assert not dest.exists(),'Preserve any earlier atlas';dest.mkdir(parents=True)
    for p in BASE.iterdir():
        if p.is_file():shutil.copy2(p,dest/p.name)
    manifest=read(BASE/'manifest.json');old_rows=list(csv.DictReader((BASE/'frames.tsv').open(),delimiter='\t'))
    old_index={(int(r['slot']),int(r['alt'])):r for r in old_rows};assert len(old_rows)==66416
    owned={(29952+bank*2048+phase*8+facing,0) for bank in range(7) for phase in range(64) for facing in range(8)}
    assert owned.issubset(old_index) and all(int(old_index[k]['page'])>=25 for k in owned)
    protected=[r for r in old_rows if (int(r['slot']),int(r['alt'])) not in owned];assert len(protected)==62832 and all(int(r['page'])<25 for r in protected)
    assert len(manifest['pages'])==27
    old_team=0;old_team_slots=0
    for pn,page in enumerate(manifest['pages'][25:],25):
        pixels=np.array(Image.open(BASE/page['mask']).convert('RGBA'));old_team+=int(np.count_nonzero(pixels[:,:,0]))
        for k in owned:
            row=old_index[k]
            if int(row['page'])!=pn:continue
            x=int(row['x']);y=page['height']-int(row['y'])-int(row['h']);old_team_slots+=int(np.count_nonzero(pixels[y:y+int(row['h']),x:x+int(row['w']),0]))
    manifest['pages']=manifest['pages'][:25]
    for page in manifest['pages']:
        assert sha(BASE/page['name'])==page['sha256'].lower() and sha(BASE/page['mask'])==page['maskSha256'].lower()
    combined=ROOT/'combined';combined.mkdir(exist_ok=True);source_contract=[]
    for pattern in range(1,8):
        for block in BLOCKS:
            folder=ROOT/f'pattern_{pattern}/finished'/block;man=read(folder/'frames.json');first,count=spec(block)
            assert len(man['frames'])==count*8 and man['render']['samples']==64
            assert read(folder/'clipping.json')==[],(pattern,block,'canvas clipping')
            for i,row in enumerate(man['frames']):
                assert row['phase']==i//8+1 and row['facing']==i%8 and not row['alt']
                assert int(row['slot'].split('-')[1])==first+(pattern-1)*2048+i
                assert row['team_on_shadow_only']==0
                row['slot']=f'body_archer-{first+(pattern-1)*2048+i}'
                row['image']=str(folder/row['image']);row['mask']=str(folder/row['mask'])
            group=combined/f'pattern_{pattern}_{block}';group.mkdir(exist_ok=True);man['group']=group.name;write(group/'frames.json',man)
            source_contract.append({'pattern':pattern,'block':block,'frames':len(man['frames']),'source_sha256':man['frames'][0]['source']['sha256'],'manifest_sha256':sha(folder/'frames.json')})
    sp=importlib.util.spec_from_file_location('shared_atlas',REPO/'runtime/preview/tools/build_preview_assets.py');shared=importlib.util.module_from_spec(sp);sp.loader.exec_module(shared)
    new,_=shared.load_finished_frames(combined,None);keys=sorted(new);assert len(keys)==3584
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
    rows=[dict(r) for r in protected];offset=len(manifest['pages']);ppu=float(rows[0]['ppu']);assert abs(ppu-64/.85)<1e-6
    for i,key in enumerate(keys):
        _,slot,alt=key;assert not alt and (slot,0) in owned
        f=frames[i];page,x,y=placement[aliases[i]];w,h=f['w'],f['h']
        colours[page][y:y+h,x:x+w]=f['colour'];masks[page][y:y+h,x:x+w]=f['mask']
        rows.append(dict(slot=str(slot),alt='0',page=str(page+offset),x=str(x),y=str(heights[page]-y-h),w=str(w),h=str(h),pivot_x=f"{f['px']:.9g}",pivot_y=f"{f['py']:.9g}",ppu=f'{ppu:.9g}'))
    assert rows[:len(protected)]==protected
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
    for page in manifest['pages'][:offset]:assert sha(dest/page['name'])==page['sha256'].lower() and sha(dest/page['mask'])==page['maskSha256'].lower()
    assert {(int(r['slot']),int(r['alt'])):r for r in rows if (int(r['slot']),int(r['alt'])) not in owned}=={(int(r['slot']),int(r['alt'])):r for r in protected},'Protected row changed'
    assert len(rows)==len(old_rows) and {(int(r['slot']),int(r['alt'])) for r in rows}==set(old_index)
    rows.sort(key=lambda r:(int(r['slot']),int(r['alt'])))
    with (dest/'frames.tsv').open('w',newline='') as file:
        writer=csv.DictWriter(file,fieldnames=list(old_rows[0]),delimiter='\t',lineterminator='\n');writer.writeheader();writer.writerows(rows)
    manifest.update(frames=len(rows),normal=manifest['normal'],framesSha256=sha(dest/'frames.tsv'))
    team=sum(int(np.count_nonzero(mask[:,:,0])) for mask in masks);manifest['teamMaskRedPixels']+=team-old_team
    if 'teamMaskRedPixelsPerSlot' in manifest:manifest['teamMaskRedPixelsPerSlot']-=old_team_slots
    if 'teamMaskRedPixelsPerSlot' in manifest:manifest['teamMaskRedPixelsPerSlot']+=sum(int(np.count_nonzero(f['mask'][:,:,0])) for f in frames)
    assert sum(manifest['framesFrom'].values())==len(old_rows)
    for s in source_contract:assert manifest['framesFrom'].pop(f"r80_pattern_{s['pattern']}_{s['block']}")==s['frames'];manifest['framesFrom'][f"r82_pattern_{s['pattern']}_{s['block']}"]=s['frames']
    assert sum(manifest['framesFrom'].values())==len(rows)
    contract={'dig_first':29952,'pattern_stride':2048,'phases':64,'cycle_updates':64,'cycle_seconds':1.6,'updates_per_second':40,'fill':'same bank in reverse','max_slot':99327,'patterns':7,'facings':8,'size_factor':.85,'source_approval':'art/sentinel/review/dig_belt_axe_r81/approval.json','source':baseline['approved_scene'],'runtime':'unchanged installed compiled dense-dig selector','live_acceptance':'pending author'}
    manifest['sentinelR82']=contract;write(dest/'manifest.json',manifest);write(dest/'sentinel_r82.json',contract)
    write(dest/'coverage.json',{'normal':manifest['normal'],'alternate':manifest['alternate'],'r82_replaced_dense_frames':len(keys),'banks':[{'pattern':i+1,'status':'complete'} for i in range(7)]})
    report={'manifest_sha256':sha(dest/'manifest.json'),'frames':len(rows),'replacement_dense_frames':len(keys),'unique_new_pixel_frames':len(unique),'identical_pixel_aliases':len(keys)-len(unique),'replacement_texture_pair_GiB':round(sum(4096*h*8 for h in heights)/1024**3,3),'total_texture_pair_GiB':round(sum(p['width']*p['height']*8 for p in manifest['pages'])/1024**3,3),'installed_rows_unchanged':len(protected),'old_pages_unchanged':offset,'old_owned_team_pixels_removed':old_team,'old_owned_team_pixels_per_slot_removed':old_team_slots,'all_new_crops_masks_roundtrip':True,'ppu':ppu,'max_slot':max(int(r['slot']) for r in rows),'sources':source_contract,'contract':contract,'author_game_acceptance':'pending'}
    write(ROOT/'pack_audit.json',report);print(json.dumps({k:v for k,v in report.items() if k!='sources'}))
if __name__=='__main__':main()
