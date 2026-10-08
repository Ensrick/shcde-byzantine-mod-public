"""Replace only approved idle/movement coverage in the actual installed Vanguard atlas."""
import argparse, csv, json, shutil, hashlib
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw

sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest().upper()
read=lambda p:json.loads(Path(p).read_text(encoding='utf-8'))
def main():
    ap=argparse.ArgumentParser();ap.add_argument('--plan',type=Path,required=True);a=ap.parse_args()
    plan=read(a.plan);root=Path(plan['output']);base=root/'failed_baseline/Vanguard/body_skirmisher'
    out=root/'atlas/body_skirmisher';out.mkdir(parents=True,exist_ok=False)
    manifest=read(base/'manifest.json');old_strengths=manifest['pageTeamMaskStrengths'][:]
    assert sha(base/'manifest.json')==plan['baseline_atlas_sha256']
    for p in manifest['pages']:
        for key,hkey in [('name','sha256'),('mask','maskSha256')]:
            assert sha(base/p[key])==p[hkey];shutil.copy2(base/p[key],out/p[key])
    with (base/'frames.tsv').open(newline='') as f:old=list(csv.DictReader(f,delimiter='\t'))
    old_by_key={(r['slot'],r['alt']):r for r in old};pending=[];sources=[]
    for g in plan['groups']:
        d=root/'frames'/g['name'];m=read(d/'frames.json');sources.append(m['source'])
        assert len(m['frames'])==256
        for r in m['frames']:
            im=Image.open(d/r['image']).convert('RGBA');mask=Image.open(d/r['mask']).convert('RGBA')
            box=im.getchannel('A').getbbox();assert box and min(box[:2])>0 and max(box[2:])<384
            c=np.asarray(im.crop(box));t=np.asarray(mask.crop(box));assert np.array_equal(c[:,:,3],t[:,:,3])
            # The finisher's team_pixels counts only R >= 128. Shield-facing
            # sprint poses can completely occlude solid sleeve pixels while
            # retaining weaker antialiased team coverage. Verify actual mask
            # coverage, and retain a solid-region check for the complete group.
            assert np.count_nonzero(t[:,:,0])>0 and r['shadow_only_pixels']>0 and r['team_on_shadow_only']==0
            phase=r['phase'];facing=r['facing'];keys=[]
            if g['kind']=='movement':keys=[(g['first']+(phase//2)*8+facing,phase%2)]
            else:
                keys=[(g['first']+phase*8+facing,0)]
                if phase%2==0:
                    first={'alert_javelin':984,'rest_javelin':1112,'alert_sword':1240,'rest_sword':1368}[g['name']]
                    keys.append((first+(phase//2)*8+facing,0))
            px,py=m['camera']['pivot_px_bottom_left'];h,w=c.shape[:2]
            pending.append(dict(keys=keys,w=w,h=h,c=c,m=t,pivot_x=(px-box[0])/w,
                pivot_y=(py-(384-box[3]))/h,group=g['name'],phase=phase,facing=facing))
        assert sum(r['team_pixels'] for r in m['frames'])>0, g['name']
    replaced={(str(slot),str(alt)) for p in pending for slot,alt in p['keys']}
    rows=[r for r in old if (r['slot'],r['alt']) not in replaced]
    size=4096;offset=len(manifest['pages']);page=offset;x=y=shelf=0;placements=[];pages={}
    for p in sorted(pending,key=lambda p:-p['h']):
        if x+p['w']+2>size:x=0;y+=shelf+2;shelf=0
        if y+p['h']+2>size:page+=1;x=y=shelf=0
        placements.append((p,page,x,y));pages[page]=max(pages.get(page,0),y+p['h']+2)
        x+=p['w']+2;shelf=max(shelf,p['h'])
    for page,height in pages.items():
        height=(height+3)//4*4;c=np.zeros((height,size,4),np.uint8);m=np.zeros_like(c)
        for p,n,x,y in placements:
            if n!=page:continue
            c[y:y+p['h'],x:x+p['w']]=p['c'];m[y:y+p['h'],x:x+p['w']]=p['m']
            for slot,alt in p['keys']:
                rows.append(dict(slot=str(slot),alt=str(alt),page=str(page),x=str(x),y=str(height-y-p['h']),
                    w=str(p['w']),h=str(p['h']),pivot_x=f"{p['pivot_x']:.9f}",pivot_y=f"{p['pivot_y']:.9f}",ppu='64'))
        Image.fromarray(c).save(out/f'page{page}.png');Image.fromarray(m).save(out/f'page{page}_m.png')
        cc=np.asarray(Image.open(out/f'page{page}.png'));mm=np.asarray(Image.open(out/f'page{page}_m.png'))
        for p,n,x,y in placements:
            if n==page:
                assert np.array_equal(cc[y:y+p['h'],x:x+p['w']],p['c'])
                assert np.array_equal(mm[y:y+p['h'],x:x+p['w']],p['m'])
        manifest['pages'].append(dict(name=f'page{page}.png',mask=f'page{page}_m.png',width=size,height=height,
            sha256=sha(out/f'page{page}.png'),maskSha256=sha(out/f'page{page}_m.png')))
    rows.sort(key=lambda r:(int(r['slot']),int(r['alt'])))
    assert len({(r['slot'],r['alt']) for r in rows})==len(rows)
    preserved={(r['slot'],r['alt']):r for r in rows if int(r['page'])<offset}
    assert all(preserved[key]==r for key,r in old_by_key.items() if key not in replaced)
    assert max(int(r['slot']) for r in rows)==4575
    with (out/'frames.tsv').open('w',newline='\n',encoding='utf-8') as f:
        writer=csv.DictWriter(f,fieldnames=list(old[0]),delimiter='\t',lineterminator='\n');writer.writeheader();writer.writerows(rows)
    manifest.update(frames=len(rows),normal=sum(r['alt']=='0' for r in rows),alternate=sum(r['alt']=='1' for r in rows),
        framesSha256=sha(out/'frames.tsv'),teamColour='R123 approved current-model idle/movement and R122 melee/Cheer; model-derived masks 0.94',
        r123Sources=sources,r123Scope=plan['scope'])
    manifest['pageTeamMaskStrengths']=old_strengths+[.94]*len(pages)
    manifest['teamMaskRedPixels']=sum(int(np.count_nonzero(np.asarray(Image.open(out/p['mask']))[:,:,0])) for p in manifest['pages'])
    (out/'manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
    audit={'new_rendered_frames':len(pending),'replaced_keys':len(replaced & set(old_by_key)),
        'new_idle_keys':1024,'unchanged_rows':len(preserved),'all_new_crops_masks_roundtrip':True,
        'r122_attacks_cheer_preserved':all(preserved[k]==r for k,r in old_by_key.items() if 512<=int(k[0])<=767 or 3200<=int(k[0])<=3551),
        'blocked_dig_preserved':all(preserved[k]==r for k,r in old_by_key.items() if 768<=int(k[0])<=887),
        'frames':len(rows),'max_slot':4575,'manifest_sha256':sha(out/'manifest.json'),'author_acceptance':'pending'}
    assert audit['r122_attacks_cheer_preserved'] and audit['blocked_dig_preserved']
    (root/'pack_audit.json').write_text(json.dumps(audit,indent=2)+'\n');print(json.dumps(audit),flush=True)
    # Native editor and recruitment thumbnails also show the actual current model.
    r=read(root/'frames/alert_javelin/frames.json')['frames']
    f=next(f for f in r if f['phase']==0 and f['facing']==3)
    im=Image.open(root/'frames/alert_javelin'/f['image']).convert('RGBA');im=im.crop(im.getchannel('A').getbbox())
    for name,size in [('button.png',(96,76)),('menu_vanguard.png',(44,55))]:
        thumb=im.copy();thumb.thumbnail((size[0]-2,size[1]-2),Image.Resampling.LANCZOS)
        canvas=Image.new('RGBA',size);canvas.alpha_composite(thumb,((size[0]-thumb.width)//2,size[1]-thumb.height));canvas.save(root/name)

if __name__=='__main__':main()
