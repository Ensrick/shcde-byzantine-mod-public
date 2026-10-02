"""Omit the separately composited ground-shadow layer from approved climb sprites.

Reuses frozen Cycles body renders; keeps existing atlas rectangles and all pivots.
Before changing a page, prove the original finished crops match installed pixels.
"""
from pathlib import Path
import csv,json,hashlib,shutil,subprocess,sys
import numpy as np
from PIL import Image
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2];HOP=HERE.parent
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest().upper()
def read(p):return json.loads(p.read_text())
def inventory(root):return {p.relative_to(root).as_posix():sha(p) for p in sorted(root.rglob('*')) if p.is_file()}
source=ROOT/'runtime/preview/out/units/Hoplite';candidate=HERE/'out/staged/units/Hoplite'
assert not candidate.exists(),'Preserve an existing candidate'
before=inventory(source);shutil.copytree(source,candidate)
frozen=read(HOP/'game_ready_ladder_r3/inputs.json')
input_hashes={};checks=[];removed=0;team_pixels=0
for appearance in sorted((source/'variants').iterdir()):
    key=appearance.name;pattern,beard=key.rsplit('_',1)
    work=HOP/'game_ready_ladder_r3/out'/pattern/beard
    raw=work/'raw/ladder_private';finished=work/'frames/ladder_private'
    raw_doc=read(raw/'frames.json');finished_doc=read(finished/'frames.json')
    assert raw_doc['base_sha256'].lower()==frozen['patterns'][pattern]['sha256'].lower()
    assert raw_doc['ladder_recipe']=='approved R3 rigid 30-degree tilt; native screen-step compensation during pack'
    assert not finished_doc['finish']['body_finish']
    input_hashes[(raw/'frames.json').relative_to(ROOT).as_posix()]=sha(raw/'frames.json')
    input_hashes[(finished/'frames.json').relative_to(ROOT).as_posix()]=sha(finished/'frames.json')
    records={int(r['slot'].rsplit('-',1)[1]):r for r in finished_doc['frames']}
    raw_records={int(r['slot'].rsplit('-',1)[1]):r for r in raw_doc['frames']}
    track=candidate/'variants'/key/'body_pikeman_ladder';manifest=read(track/'manifest.json')
    table=track/'frames.tsv';rows=list(csv.DictReader(table.open(),delimiter='\t'))
    assert len(rows)==96 and manifest['ladderR3']['angle_from_vertical_deg']==30
    assert 'ladderAlignmentR4' in manifest
    pages=[];masks=[];count=0;shadow_pixels=0
    for page in manifest['pages']:
        with Image.open(track/page['name']) as im,Image.open(track/page['mask']) as mask:
            pages.append(np.array(im));masks.append(np.array(mask))
    W,H=raw_doc['camera']['canvas'];py=raw_doc['camera']['pivot_px_top_left'][1];mk=raw_doc['mask']
    green=np.broadcast_to(np.clip(np.rint(mk['green_intercept']+mk['green_slope_per_px']*(np.arange(H)[:,None]-py)),0,255).astype(np.uint8),(H,W))
    for row in rows:
        slot=int(row['slot']);rec=records[slot];r=raw_records[slot];bounds=tuple(rec['finished_bounds'])
        assert bounds[2]-bounds[0]==int(row['w']) and bounds[3]-bounds[1]==int(row['h'])
        p=int(row['page']);x,y,w,h=(int(row[k]) for k in ('x','y','w','h'));top=pages[p].shape[0]-y-h
        old=pages[p][top:top+h,x:x+w].copy();old_mask=masks[p][top:top+h,x:x+w].copy()
        paths=(finished/rec['image'],finished/rec['mask'],raw/r['image'],raw/r['raw_mask'])
        for path in paths:input_hashes[path.relative_to(ROOT).as_posix()]=sha(path)
        with Image.open(paths[0]) as im,Image.open(paths[1]) as mask:
            assert np.array_equal(old,np.array(im.crop(bounds))),'Raw cache differs from installed body/shadow'
            assert np.array_equal(old_mask,np.array(mask.crop(bounds))),'Raw cache differs from installed mask'
        with Image.open(paths[2]) as im,Image.open(paths[3]) as mask:
            beauty=np.array(im.convert('RGBA'));raw_mask=np.array(mask.convert('RGBA'))
            body_bounds=im.getchannel('A').getbbox()
        assert beauty.shape==raw_mask.shape==(H,W,4)
        assert body_bounds[0]>=bounds[0] and body_bounds[1]>=bounds[1] and body_bounds[2]<=bounds[2] and body_bounds[3]<=bounds[3]
        # Same native cutaway ramp and team regions, with no shadow alpha underneath.
        mask=np.zeros_like(beauty);mask[:,:,0]=raw_mask[:,:,0];mask[:,:,1]=green;mask[:,:,3]=beauty[:,:,3]
        mask[beauty[:,:,3]==0]=0
        l,t,rr,b=bounds;body=beauty[t:b,l:rr].copy();body_mask=mask[t:b,l:rr].copy()
        opaque=body[:,:,3]==255
        assert np.array_equal(body[opaque],old[opaque]),'Opaque body changed'
        assert np.array_equal(body_mask[:,:,0][opaque],old_mask[:,:,0][opaque]),'Opaque team regions changed'
        assert np.array_equal(body_mask[:,:,1][body[:,:,3]>0],old_mask[:,:,1][body[:,:,3]>0]),'Body cutaway ramp changed'
        shadow_only=(old[:,:,3]>0)&(body[:,:,3]==0)
        n=int(shadow_only.sum());assert n>0
        assert not body[:,:,3][shadow_only].any() and not body_mask[shadow_only].any()
        pages[p][top:top+h,x:x+w]=body;masks[p][top:top+h,x:x+w]=body_mask
        count+=int(np.count_nonzero(body_mask[:,:,0]));shadow_pixels+=n;removed+=n
        checks.append({'appearance':key,'slot':slot,'removed_shadow_only_pixels':n,'body_opaque_equal':True,
            'body_matches_original_cycles_rgba':True,'mask_alpha_matches_body':bool(np.array_equal(body[:,:,3],body_mask[:,:,3]))})
    for i,page in enumerate(manifest['pages']):
        Image.fromarray(pages[i]).save(track/page['name'],optimize=False)
        Image.fromarray(masks[i]).save(track/page['mask'],optimize=False)
        page['sha256']=sha(track/page['name']);page['maskSha256']=sha(track/page['mask'])
        # Verify serialized page pixels, not just the in-memory candidate.
        with Image.open(track/page['name']) as im,Image.open(track/page['mask']) as mask:
            assert np.array_equal(np.array(im),pages[i]) and np.array_equal(np.array(mask),masks[i])
    assert sha(table)==before['variants/'+key+'/body_pikeman_ladder/frames.tsv']
    manifest['teamMaskRedPixels']=count;team_pixels+=count
    manifest['ladderShadowR5']={'ground_shadow':False,'method':'original Cycles body RGBA, omit separate ground-shadow finishing layer',
        'frames':96,'shadow_only_pixels_removed':shadow_pixels,'opaque_body_identical':True,'all_frame_table_fields_identical':True,
        'repacked':False,'native_cutaway_ramp_preserved':True,'team_regions_preserved':True}
    (track/'manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
    print('NO SHADOW',key,'96 frames;',shadow_pixels,'shadow-only pixels removed',flush=True)
# Default plain track stays exactly equal to its appearance.
default=candidate/'body_pikeman_ladder'
for p in (candidate/'variants/plain_clean/body_pikeman_ladder').iterdir():shutil.copy2(p,default/p.name)
contents={p.relative_to(candidate).as_posix():sha(p).lower() for p in sorted(candidate.rglob('*')) if p.is_file() and p.name!='assets.sha256'}
(candidate/'assets.sha256').write_text(''.join(h+'\t'+p.replace('/','\\')+'\n' for p,h in contents.items()),encoding='utf-8',newline='\n')
after=inventory(candidate);changed=sorted(p for p in before if before[p]!=after[p]);assert set(before)==set(after)
tracks=['body_pikeman_ladder']+['variants/'+p.name+'/body_pikeman_ladder' for p in sorted((source/'variants').iterdir())]
allowed={'assets.sha256'}|{r+'/'+n for r in tracks for n in ('manifest.json','page0.png','page0_m.png')}
assert set(changed)==allowed and len(changed)==46
assert all(before[p]==after[p] for p in before if p not in allowed)
subprocess.run([sys.executable,str(HOP/'game_ready_r1/check.py'),'--package',str(HERE/'out/staged'),'--report',str(HERE/'decoded_checks.json')],check=True)
(HERE/'out/source_hashes.json').write_text(json.dumps(input_hashes,indent=2)+'\n')
(HERE/'out/frame_checks.json').write_text(json.dumps(checks,indent=2)+'\n')
receipt={'schema':'hoplite_ladder_no_shadow_r5_export/1','author':'The ladder animation is good; they do not need a shadow while climbing',
    'baseline_commit':'fe5147f','frames_checked':len(checks),'installed_frame_count':1440,'appearances':14,
    'shadow_only_pixels_removed_unique_frames':removed,'body_opaque_identical':True,'body_rgba_matches_original_cycles':True,
    'all_frame_tables_identical':True,'all_model_motion_and_alignment_preserved':True,'ground_shadow':False,
    'source_hash_count':len(input_hashes),'source_hashes_sha256':sha(HERE/'out/source_hashes.json'),
    'frame_checks_sha256':sha(HERE/'out/frame_checks.json'),'decoded_checks_sha256':sha(HERE/'decoded_checks.json'),
    'before':before,'after':after,'changed':changed,'status':'Shadow-free climbing art validated; pending art-only installation'}
(HERE/'receipt.json').write_text(json.dumps(receipt,indent=2)+'\n')
print('PASSED:',len(checks),'unique climb frames;',len(changed),'ladder/inventory files changed;',len(after)-len(changed),'unit files identical',flush=True)
