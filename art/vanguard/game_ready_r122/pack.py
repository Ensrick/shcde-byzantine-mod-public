"""Append approved pixels to an immutable installed atlas; verify every new crop."""
import csv, hashlib, json, shutil
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw

HERE=Path(__file__).resolve().parent;REPO=HERE.parents[2]
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest().upper()
plan=json.loads((HERE/'plan.json').read_text());root=Path(plan['output'])
installed=json.loads((REPO/'runtime/units/installed.json').read_text())
base=Path(installed['game'])/'BepInEx/plugins/ByzantineUnits/units/Vanguard/body_skirmisher'
out=root/'atlas/body_skirmisher';out.mkdir(parents=True,exist_ok=True)
manifest=json.loads((base/'manifest.json').read_text());baseline={'manifest':sha(base/'manifest.json'),'frames':sha(base/'frames.tsv'),'pages':{}}
for p in manifest['pages']:
    for key,hkey in [('name','sha256'),('mask','maskSha256')]:
        assert sha(base/p[key])==p[hkey]
        shutil.copy2(base/p[key],out/p[key]);baseline['pages'][p[key]]=p[hkey]
with (base/'frames.tsv').open(newline='') as f:rows=list(csv.DictReader(f,delimiter='\t'))
old_rows={(r['slot'],r['alt']):dict(r) for r in rows}
new=[];sources=[];replaced=set()
for g in plan['groups']:
    d=root/'frames'/g['name'];m=json.loads((d/'frames.json').read_text());sources.append(m['source'])
    assert len(m['frames'])==len(g['samples'])*8
    for rec in m['frames']:
        im=Image.open(d/rec['image']).convert('RGBA');mask=Image.open(d/rec['mask']).convert('RGBA');box=im.getchannel('A').getbbox()
        assert box and min(box[:2])>0 and max(box[2:])<384
        c=np.asarray(im.crop(box));t=np.asarray(mask.crop(box));assert np.array_equal(c[:,:,3],t[:,:,3])
        assert rec['team_pixels']>0 and rec['team_on_shadow_only']==0
        assert rec['shadow_only_pixels']>0
        slot=int(rec['slot'].rsplit('-',1)[1]);replaced.add((str(slot),'0'))
        px,py=m['camera']['pivot_px_bottom_left'];h,w=c.shape[:2]
        new.append(dict(slot=slot,alt=0,w=w,h=h,c=c,m=t,pivot_x=(px-box[0])/w,pivot_y=(py-(384-box[3]))/h,ppu=64,group=g['name'],phase=rec['phase'],facing=rec['facing']))
rows=[r for r in rows if (r['slot'],r['alt']) not in replaced]
size=4096;x=y=shelf=0;offset=len(manifest['pages']);placements=[]
for f in sorted(new,key=lambda f:-f['h']):
    if x+f['w']+2>size:x=0;y+=shelf+2;shelf=0
    assert y+f['h']+2<size
    placements.append((f,x,y));x+=f['w']+2;shelf=max(shelf,f['h'])
height=(y+shelf+3)//4*4;c=np.zeros((height,size,4),np.uint8);m=np.zeros_like(c)
for f,x,y in placements:
    c[y:y+f['h'],x:x+f['w']]=f['c'];m[y:y+f['h'],x:x+f['w']]=f['m']
    rows.append(dict(slot=str(f['slot']),alt='0',page=str(offset),x=str(x),y=str(height-y-f['h']),w=str(f['w']),h=str(f['h']),pivot_x=f"{f['pivot_x']:.9f}",pivot_y=f"{f['pivot_y']:.9f}",ppu='64'))
Image.fromarray(c).save(out/f'page{offset}.png');Image.fromarray(m).save(out/f'page{offset}_m.png')
cc=np.asarray(Image.open(out/f'page{offset}.png'));mm=np.asarray(Image.open(out/f'page{offset}_m.png'))
for f,x,y in placements:
    assert np.array_equal(cc[y:y+f['h'],x:x+f['w']],f['c'])
    assert np.array_equal(mm[y:y+f['h'],x:x+f['w']],f['m'])
rows.sort(key=lambda r:(int(r['slot']),int(r['alt'])))
assert len({(r['slot'],r['alt']) for r in rows})==len(rows)
assert max(int(r['slot']) for r in rows)==plan['max_slot']
preserved={(r['slot'],r['alt']):r for r in rows if int(r['page'])<offset}
assert all(preserved[key]==value for key,value in old_rows.items() if key not in replaced)
dig_keys=[key for key in old_rows if 768<=int(key[0])<=887]
assert len(dig_keys)==120 and all(preserved[key]==old_rows[key] for key in dig_keys)
with (out/'frames.tsv').open('w',newline='\n',encoding='utf-8') as f:
    writer=csv.DictWriter(f,fieldnames=['slot','alt','page','x','y','w','h','pivot_x','pivot_y','ppu'],delimiter='\t',lineterminator='\n');writer.writeheader();writer.writerows(rows)
manifest['pages'].append(dict(name=f'page{offset}.png',mask=f'page{offset}_m.png',width=size,height=height,sha256=sha(out/f'page{offset}.png'),maskSha256=sha(out/f'page{offset}_m.png')))
manifest.update(frames=len(rows),normal=sum(r['alt']=='0' for r in rows),alternate=sum(r['alt']=='1' for r in rows),framesSha256=sha(out/'frames.tsv'),teamColour='Legacy pages preserved; approved R122 pages use model-derived mask strength 0.94',r122Sources=sources,r122Scope=plan['scope'])
manifest['pageTeamMaskStrengths']=[manifest.pop('teamMaskStrength',.76)]*offset+[.94]
manifest['teamMaskRedPixels']=sum(int(np.count_nonzero(np.asarray(Image.open(out/p['mask']))[:,:,0])) for p in manifest['pages'])
(out/'manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
unchanged=sum(1 for r in rows if int(r['page'])<offset)
audit=dict(schema='vanguard_scoped_atlas_audit/1',baseline=baseline,replaced_native_slots=[512,767],appended_slots=[3200,3551],new_frames=len(new),untouched_rows=unchanged,frames=len(rows),all_new_crops_roundtrip=True,all_new_frames_have_team_shadow=True,old_rows_pivots_ppu_identical=True,installed_dig_rows_preserved=len(dig_keys),source_hashes_unchanged=all(sha(g['scene']).lower()==g['sha256'] for g in plan['groups']),live_acceptance='pending author')
assert audit['source_hashes_unchanged'];(root/'atlas_audit.json').write_text(json.dumps(audit,indent=2)+'\n')
# Diagnostic uses the game's multiply-by-mask tint equation. Palette approximations labelled.
colours={'Red':(230,45,35),'Blue':(45,85,220),'Green':(60,170,60),'Yellow':(235,200,40)}
sheet=Image.new('RGB',(8*135,4*145+32),(42,39,35));draw=ImageDraw.Draw(sheet)
draw.text((12,8),'Vanguard R122 - model masks; game shader formula; approximate palette; 1x + 2x detail',fill='white')
for j,(label,tint) in enumerate(colours.items()):
    for facing in range(8):
        f=next(f for f in new if f['group']=='thrust' and f['phase']==0 and f['facing']==facing)
        a=f['c'].copy();r=f['m'][:,:,0:1].astype(float)/255
        a[:,:,:3]=np.rint(a[:,:,:3]*((1-r)+r*np.array(tint)/255)).astype(np.uint8)
        im=Image.fromarray(a);bg=Image.new('RGBA',im.size,(122,104,74,255));bg.alpha_composite(im)
        x=facing*135;y=32+j*145;draw.text((x+4,y),label+' / '+str(facing),fill='white')
        sheet.paste(bg.convert('RGB'),(x+8,y+16))
sheet.save(root/'team_colour_preview.png')
# Larger detail sheet rather than interpolating the actual production pixels.
sheet.resize((2160,1224),Image.Resampling.NEAREST).save(root/'team_colour_preview_2x.png')
print('PACKED',audit)
