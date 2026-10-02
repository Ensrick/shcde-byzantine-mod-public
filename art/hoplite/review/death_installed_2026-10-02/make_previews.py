"""Read-only previews of the currently installed Hoplite death sprites."""
from pathlib import Path
import csv,json,sys,hashlib,math
import numpy as np
from PIL import Image,ImageDraw
HERE=Path(__file__).resolve().parent;HOP=HERE.parents[1]
sys.path.insert(0,str(HOP/'review/tools'))
from atlas_gif import TEAMS,font,save_gif
GAME=Path('C:/Program Files (x86)/Steam/steamapps/common/Stronghold Crusader Definitive Edition')
TRACK=GAME/'BepInEx/plugins/ByzantinePreview/units/Hoplite/variants/plain_clean/body_pikeman'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest().upper()
manifest=json.loads((TRACK/'manifest.json').read_text());table_hash=sha(TRACK/'frames.tsv')
assert table_hash==manifest['framesSha256'].upper()
rows={int(r['slot']):r for r in csv.DictReader((TRACK/'frames.tsv').open(),delimiter='\t') if r['alt']=='0'}
pages={};page_hashes={}
actions=[('forward','Forward fall',986),('back','Backward fall',602),('arrow','Arrow death',794)]
used=[rows[first+phase*8+facing] for _,_,first in actions for phase in range(24) for facing in (2,5)]
# One fixed view includes the complete dropped spear, shield and blood pool.
minx=min(-float(r['pivot_x'])*int(r['w'])*64/float(r['ppu']) for r in used)
maxx=max((1-float(r['pivot_x']))*int(r['w'])*64/float(r['ppu']) for r in used)
miny=min(-(1-float(r['pivot_y']))*int(r['h'])*64/float(r['ppu']) for r in used)
maxy=max(float(r['pivot_y'])*int(r['h'])*64/float(r['ppu']) for r in used)
CW,CH=math.ceil(maxx)-math.floor(minx)+16,math.ceil(maxy)-math.floor(miny)+16
ORIGIN=(8-math.floor(minx),8-math.floor(miny))
def tile(slot):
    r=rows[slot];p=int(r['page'])
    if p not in pages:
        spec=manifest['pages'][p]
        for key,hash_key in [('name','sha256'),('mask','maskSha256')]:
            page_hashes[spec[key]]=sha(TRACK/spec[key]);assert page_hashes[spec[key]]==spec[hash_key].upper()
        with Image.open(TRACK/spec['name']) as im,Image.open(TRACK/spec['mask']) as mask:pages[p]=(np.array(im),np.array(mask))
    a,m=pages[p];x,y,w,h=(int(r[k]) for k in ('x','y','w','h'));top=a.shape[0]-y-h
    body=a[top:top+h,x:x+w].copy();mask=m[top:top+h,x:x+w]
    assert np.array_equal(body[:,:,3],mask[:,:,3])
    amt=mask[:,:,0:1]/255.;body[:,:,:3]=np.rint(body[:,:,:3]*(1-amt+amt*TEAMS['red'])).astype(np.uint8)
    scale=64/float(r['ppu']);sprite=Image.fromarray(body).resize((round(w*scale),round(h*scale)),Image.Resampling.NEAREST)
    canvas=Image.new('RGBA',(CW,CH),(102,95,84,255));px=ORIGIN[0]-float(r['pivot_x'])*w*scale;py=ORIGIN[1]-(1-float(r['pivot_y']))*h*scale
    bounds=sprite.getchannel('A').getbbox();assert bounds
    assert round(px)+bounds[0]>=0 and round(py)+bounds[1]>=0 and round(px)+bounds[2]<=CW and round(py)+bounds[3]<=CH
    canvas.alpha_composite(sprite,(round(px),round(py)))
    return canvas.convert('RGB').resize((CW*2,CH*2),Image.Resampling.NEAREST)
FW,FH=CW*4,CH*2+40
checks=[];proof=Image.new('RGB',(FW,FH*3),(58,60,63))
for index,(name,title,first) in enumerate(actions):
    frames=[]
    for phase in range(24):
        frame=Image.new('RGB',(FW,FH),(58,60,63));draw=ImageDraw.Draw(frame)
        draw.text((12,8),title,font=font(20),fill='white')
        for col,facing in enumerate((2,5)):
            slot=first+phase*8+facing;frame.paste(tile(slot),(col*CW*2,40));checks.append({'action':name,'phase':phase+1,'facing':facing,'slot':slot})
        frames.append(frame)
    # Native fall phase interval is 75 ms. GIF centiseconds alternate 80/70.
    # Shorten only the final corpse hold to 1 second for a useful review loop.
    delays=[80 if i%2==0 else 70 for i in range(24)];delays[-1]=1000
    save_gif(HERE/f'hoplite_death_{name}.gif',frames,delays)
    proof.paste(frames[-1],(0,index*FH))
    # Decode every delivered frame and verify the final held pose is retained.
    with Image.open(HERE/f'hoplite_death_{name}.gif') as gif:
        for i in range(gif.n_frames):gif.seek(i);gif.convert('RGB').load()
        assert gif.info['duration']>=1000
proof.save(HERE/'death_final_poses.png')
assert len(checks)==144
assert sha(TRACK/'frames.tsv')==table_hash
for p,h in page_hashes.items():assert sha(TRACK/p)==h
(HERE/'preview.json').write_text(json.dumps({'source':str(TRACK),'frames_table_sha256':table_hash,'pages_sha256':page_hashes,
    'appearance':'plain_clean','facings':[2,5],'team':'red','display_zoom':2,'source_sprite_scale':.9,
    'phases_each':24,'frame_crops_checked':len(checks),'pose_interval_ms':75,'review_corpse_hold_ms':1000,
    'native_corpse_hold_ms':4500,'game_launched':False,'installed_files_changed':False},indent=2)+'\n')
(HERE/'README.md').write_text('Read-only previews from the current installed Hoplite plain/clean atlas.\nThree approved death motions: forward fall, backward fall and backward fall with arrow.\nTwo game-camera facings (2 and 5), red team, 0.9 installed scale enlarged 2x. Native pose order and approximately 75 ms phase intervals; final corpse held 1 second for review instead of the native 4.5 seconds.\nAll 144 crops/slots, page/table hashes, alpha and canvas bounds checked; all delivered GIF frames decoded. Offline previews, no game launch or installed-file changes. Previous approvals preserved; no new author verdict inferred.\n')
print('Verified previews from installed art:',HERE)
