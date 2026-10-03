"""Offline instanced-sprite renderer, not edited unit art or live game footage.

Native flame textures are transformed like billboards by a reproducible visual
particle plan. Combat logic never runs here. Original files remain unchanged.
"""
import csv, hashlib, json, math, sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[3]
sys.path.insert(0,str(ROOT/'runtime/preview/tools'))
from preview_hoplite_team_colour import PALETTE
PROFILE=json.loads((HERE/'profile.json').read_text(encoding='utf-8'))
ATLAS=ROOT/'runtime/preview/out/identity_units/FireSiphoner/body_arab_grenadier'
ATTACH=ATLAS.parent/'siphon_attachments.json'
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()

def particles(tick,axis):
    p=PROFILE;result=[];hz=p['simulation_hz'];start=p['pre_burst_ticks']
    for birth in range(start,start+p['burst_ticks'],p['emit_every_ticks']):
        age=tick-birth;life=p['particle_lifetime_ticks']
        if age<0 or age>=life: continue
        u=age/life
        distance=p['speed_sprite_units_per_second']*age/hz
        noise=((p['seed']+birth)*1664525+1013904223)&0xffffffff
        lateral=(noise/4294967295*2-1)*p['spread_sprite_units']*u*u
        perpendicular=(-axis[1],axis[0]);n=math.hypot(*perpendicular)
        x=axis[0]*distance+perpendicular[0]/n*lateral
        y=axis[1]*distance+perpendicular[1]/n*lateral+p['rise_sprite_units']*u*u
        width=p['width_start_pixels']+(p['width_end_pixels']-p['width_start_pixels'])*u
        length=p['length_start_pixels']+(p['length_end_pixels']-p['length_start_pixels'])*u
        alpha=min(1,(age+1)/2)*(1 if u<.55 else (1-u)/.45)
        result.append({'birth':birth,'age':age,'x':x,'y':y,'width':width,'length':length,
            'alpha':alpha,'sprite':(age//2+birth*7)%p['source_frames']})
    return result

def render_flame(size,nozzle,axis,tick,textures):
    canvas=Image.new('RGBA',size);ppu=PROFILE['pixels_per_unit']
    # +Y is up, image rows down. Native upright flame becomes a flowing tongue.
    angle=math.degrees(math.atan2(axis[1],axis[0]))-90
    for part in particles(tick,axis):
        im=textures[part['sprite']]
        im=im.resize((max(1,round(part['width'])),max(1,round(part['length']))),Image.Resampling.BILINEAR)
        im=im.rotate(angle,resample=Image.Resampling.BICUBIC,expand=True)
        alpha=im.getchannel('A').point(lambda a:round(a*part['alpha']));im.putalpha(alpha)
        x=nozzle[0]+part['x']*ppu;y=nozzle[1]-part['y']*ppu
        # Center of billboard is displaced half its length down the stream so
        # the initial bright base starts at the nozzle rather than on the hands.
        n=math.hypot(*axis);x+=axis[0]/n*part['length']*.3;y-=axis[1]/n*part['length']*.3
        canvas.alpha_composite(im,(round(x-im.width/2),round(y-im.height/2)))
    return canvas

def crop_body(row,pages,masks):
    x,y,w,h=(int(row[k]) for k in ('x','y','w','h'));page=int(row['page'])
    top=pages[page].height-y-h
    im=pages[page].crop((x,top,x+w,top+h));mask=masks[page].crop((x,top,x+w,top+h))
    arr=np.asarray(im).copy();rgb=arr[:,:,:3].astype(float)/255
    m=np.asarray(mask)[:,:,:3].astype(float)/255;team=np.array(PALETTE[1])
    # Same existing palette equation as game_r1/review_packed.py.
    tint=np.clip(rgb*(1-m[:,:,0:1])+rgb*team*m[:,:,0:1],0,1)
    arr[:,:,:3]=np.rint(tint*255).astype(np.uint8)
    return Image.fromarray(arr),(-float(row['pivot_x'])*w,-(1-float(row['pivot_y']))*h)

def main():
    review=HERE/'review';review.mkdir(exist_ok=True)
    manifest=json.loads((ATLAS/'manifest.json').read_text(encoding='utf-8'))
    pages=[Image.open(ATLAS/p['name']).convert('RGBA') for p in manifest['pages']]
    masks=[Image.open(ATLAS/p['mask']).convert('RGBA') for p in manifest['pages']]
    rows={(int(r['slot']),r['alt']=='1'):r for r in csv.DictReader((ATLAS/'frames.tsv').open(encoding='utf-8'),delimiter='\t')}
    attachments=json.loads(ATTACH.read_text(encoding='utf-8'))
    textures=[Image.open(HERE/'native'/f'body_fire-{i}.png').convert('RGBA') for i in range(32)]
    total=PROFILE['pre_burst_ticks']+PROFILE['burst_ticks']+PROFILE['particle_lifetime_ticks']+10
    cells=[];labels=('back-right','right','front-right','front','front-left','left','back-left','back')
    for f in range(8):
        cells.append(next(r for r in attachments['frames'] if r['block']=='aim' and r['phase']==19 and r['facing']==f and not r['alt']))
    for block in ('private_aim_low','private_aim_high'):
        cells.append(next(r for r in attachments['frames'] if r['block']==block and r['native_projectile_event'] and r['facing']==1 and not r['alt']))
    cw,ch=600,370;frames=[];angle_frames=[];isolated=[];clip_count=0;max_alive=0
    proof_plans=[]
    for tick in range(0,total,2):
        sheet=Image.new('RGB',(cw*4,ch*2),(52,55,46));angles=Image.new('RGB',(cw*3,ch),(52,55,46))
        for i,rec in enumerate(cells):
            pivot=(cw//2,260);axis=rec['axis_screen'];off=rec['offset_px'];nozzle=(pivot[0]+off[0],pivot[1]-off[1])
            body,top=crop_body(rows[(rec['slot'],False)],pages,masks)
            b=Image.new('RGBA',(cw,ch));b.alpha_composite(body,(round(pivot[0]+top[0]),round(pivot[1]+top[1])))
            flame=render_flame((cw,ch),nozzle,axis,tick,textures);bbox=flame.getbbox()
            if bbox and (bbox[0]==0 or bbox[1]==0 or bbox[2]==cw or bbox[3]==ch):clip_count+=1
            # First pass is explicitly a flat overlay. Depth/wall/fog are runtime work.
            b.alpha_composite(flame);d=ImageDraw.Draw(b)
            label=labels[i] if i<8 else ('low' if i==8 else 'high')
            d.text((12,8),f'{label} | native flame sprite instances',fill='white')
            if i<8:sheet.paste(b,((i%4)*cw,(i//4)*ch),b)
            if i in (1,8,9):angles.paste(b,({8:0,1:1,9:2}[i]*cw,0),b)
            max_alive=max(max_alive,len(particles(tick,axis)))
            if tick==28:proof_plans.append({'slot':rec['slot'],'facing':rec['facing'],'nozzle_px':list(nozzle),'axis_screen':axis,'particles':particles(tick,axis)})
        frames.append(sheet);angle_frames.append(angles)
        plain=Image.new('RGBA',(470,180),(52,55,46,255));plain.alpha_composite(render_flame(plain.size,(50,110),(1,0),tick,textures));isolated.append(plain.convert('RGB'))
    for name,images in (('eight_directions.gif',frames),('aim_bands.gif',angle_frames),('isolated_burst.gif',isolated)):
        images[0].save(review/name,save_all=True,append_images=images[1:],duration=50,loop=0,optimize=False)
    right=[im.crop((850,130,1175,280)).resize((650,300),Image.Resampling.NEAREST) for im in frames]
    right[0].save(review/'right_burst.gif',save_all=True,append_images=right[1:],duration=50,loop=0,optimize=False)
    storyboard=Image.new('RGB',(650*3,330*2),(37,39,34));draw=ImageDraw.Draw(storyboard)
    for i,index in enumerate((0,5,14,23,31,41)):
        x=(i%3)*650;y=(i//3)*330
        storyboard.paste(right[index],(x,y+25));draw.text((x+8,y+7),f'tick {index*2}: '+('off' if index==0 or index==41 else 'burst/tail'),fill='white')
    storyboard.save(review/'burst_phases.jpg',quality=93)
    frames[14].save(review/'eight_directions.jpg',quality=93)
    angle_frames[14].save(review/'aim_bands.jpg',quality=93)
    isolated[14].resize((940,360),Image.Resampling.NEAREST).save(review/'isolated_burst.png')
    report={'status':'visual_prototype_not_installed','attachment_sha256':sha(ATTACH),
        'model_sha256':attachments['model_sha256'],'atlas_manifest_sha256':sha(ATLAS/'manifest.json'),
        'profile_sha256':sha(HERE/'profile.json'),'native_manifest_sha256':sha(HERE/'native_manifest.json'),
        'directions':8,'additional_aim_bands':2,'ticks':total,'rendered_ticks':len(frames),
        'max_live_particles_per_unit':max_alive,'clipped_effect_frames':clip_count,
        'separate_effect':True,'source_unit_atlas_edited':False,'damage':False,'ignition':False,
        'limitations':['Offline straight-alpha billboard approximation; actual native shader and live depth/fog are untested.',
            'Uses installed finish_r1 nozzle/aim art, not yet-exported R3 footwork or +/-18-degree aim.',
            'Static firing hold used to review effect alone; no runtime attack routing or interruption claim.',
            'Range, burst duration and width are visual experiments, not accepted balance.'],
        'proof_plans':proof_plans}
    assert clip_count==0,clip_count
    (HERE/'preview_receipt.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({k:v for k,v in report.items() if k not in ('proof_plans','limitations')}))
if __name__=='__main__':main()
