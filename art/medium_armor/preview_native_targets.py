"""Three original-art GIFs requested by the author; no replacement art yet."""
from pathlib import Path
import json,math,shutil,hashlib
from PIL import Image,ImageDraw,ImageFont
HERE=Path(__file__).resolve().parent;NATIVE=HERE/'_native'
OUT=NATIVE/'preview_targets';OUT.mkdir(exist_ok=True)
worker=json.loads((NATIVE/'manifest.json').read_text())
goods=json.loads((NATIVE/'armory/manifest.json').read_text())
by_name={r['name']:r for r in worker['sprites']+goods['sprites']}
font=ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf',17)
small=ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf',13)
BG=(67,68,62,255)
def make_clip(names,stem,title,subtitle,durations,scale=4):
    records=[by_name[n] for n in names];extent=[]
    for r in records:
        b=r['alpha_bounds'];px=r['pivot']['x']*r['rect']['width'];py=(1-r['pivot']['y'])*r['rect']['height']
        extent.append((b[0]-px,b[1]-py,b[2]-px,b[3]-py))
    left=math.floor(min(b[0] for b in extent));top=math.floor(min(b[1] for b in extent))
    right=math.ceil(max(b[2] for b in extent));bottom=math.ceil(max(b[3] for b in extent))
    w,h=right-left+16,bottom-top+16;ox,oy=8-left,8-top
    frames=[]
    for i,r in enumerate(records):
        im=Image.open(HERE/r['png']).convert('RGBA')
        assert hashlib.sha256((HERE/r['png']).read_bytes()).hexdigest()==r['sha256']
        px=r['pivot']['x']*r['rect']['width'];py=(1-r['pivot']['y'])*r['rect']['height']
        x,y=round(ox-px),round(oy-py);b=r['alpha_bounds']
        assert x+b[0]>=0 and y+b[1]>=0 and x+b[2]<=w and y+b[3]<=h
        panel=Image.new('RGBA',(w,h),BG);panel.alpha_composite(im,(x,y))
        panel=panel.resize((w*scale,h*scale),Image.Resampling.NEAREST)
        frame=Image.new('RGB',(max(560,w*scale+24),h*scale+100),BG[:3]);frame.paste(panel,((frame.width-panel.width)//2,76))
        d=ImageDraw.Draw(frame);d.text((16,10),title,font=font,fill=(250,240,215))
        d.text((16,35),subtitle,font=small,fill=(215,215,205))
        d.text((16,54),f'{i+1:02}/{len(records)}   {r["name"]}',font=small,fill=(190,190,175))
        frames.append(frame)
    # One palette across the whole loop avoids palette changes between poses.
    contact=Image.new('RGB',(frames[0].width*4,frames[0].height*4),BG[:3])
    for i,f in enumerate(frames):contact.paste(f,((i%4)*f.width,(i//4)*f.height))
    palette=contact.quantize(colors=256)
    indexed=[f.quantize(palette=palette,dither=Image.Dither.NONE) for f in frames]
    indexed[0].save(OUT/(stem+'.gif'),save_all=True,append_images=indexed[1:],duration=durations,loop=0,disposal=2,optimize=False)
    frames[0].save(OUT/(stem+'.png'))
    # Four timeline samples at their full preview scale for visual inspection.
    proof=Image.new('RGB',(frames[0].width*2,frames[0].height*2),BG[:3])
    for k,i in enumerate((0,5,10,15)):proof.paste(frames[i],((k%2)*frames[i].width,(k//2)*frames[i].height))
    proof.save(OUT/(stem+'_samples.png'))
    return {'file':stem+'.gif','source_names':names,'frame_count':len(frames),'size':list(frames[0].size),
        'durations_ms':durations,'pivot_alignment':True,'alpha_bounds_contained':True}
receipt={'status':'Original native art; review before replacement','clips':[]}
receipt['clips'].append(make_clip([f'anim_armourer-{i}' for i in range(16)],'01_workshop_cycle',
    'Armorer at the workbench','Native 16-pose sequence | 10 fps inspection speed (not measured work duration)',[100]*16))
shutil.copy2(NATIVE/'finished_armor_carry.gif',OUT/'02_heavy_armor_carry.gif')
shutil.copy2(NATIVE/'finished_armor_carry_facings.png',OUT/'02_heavy_armor_carry.png')
receipt['clips'].append({'file':'02_heavy_armor_carry.gif','source_slots':[128,255],'alternate_frames':True,
    'directions':8,'frame_count':32,'durations_ms':[50]*32,'cycle_ms':1600,
    'timing':'Derived normal-speed baseline, not a live measurement','pivot_alignment':True})
receipt['clips'].append(make_clip([f'anim_goods {i:03}' for i in range(129,145)],'03_leather_armor_rack',
    'Leather armor stored in the Armory','16 stock-display stages | stepped preview, not a game animation',
    [800]+[450]*14+[1200],scale=4))
for clip in receipt['clips']:
    p=OUT/clip['file'];im=Image.open(p);dur=0
    for i in range(im.n_frames):im.seek(i);dur+=im.info['duration']
    assert dur==sum(clip['durations_ms'])
    clip['gif_frames']=im.n_frames;clip['total_ms']=dur;clip['bytes']=p.stat().st_size
    assert clip['bytes']<5*1024*1024
(OUT/'receipt.json').write_text(json.dumps(receipt,indent=2))
(HERE/'native_targets_receipt.json').write_text(json.dumps(receipt,indent=2))
html='''<!doctype html><meta charset="utf-8"><title>Armorer and Armory source previews</title>
<style>body{background:#222625;color:#eee;font:16px system-ui;margin:32px;max-width:1100px}section{margin:32px 0;padding:24px;background:#343833;border-radius:8px}img{max-width:100%;height:auto}h1,h2{font-weight:550}p{color:#c9cec5}a{color:#e6c68d}</style>
<h1>Armorer and Armory: original game artwork</h1><p>Baseline previews for the Medium armor replacement. Click an image to open its GIF.</p>'''
for title,file,caption in [
 ('1. Workbench cycle','01_workshop_cycle.gif','The worker, bench and workpiece are baked into these 16 sprites. Shown at inspection speed.'),
 ('2. Carrying finished Heavy armor','02_heavy_armor_carry.gif','All eight directions, including the intermediate poses. The shield/armor bundle is the replacement target.'),
 ('3. Leather armor storage rack','03_leather_armor_rack.gif','The chosen Armory visual target. This cycles through stock-display levels; it does not animate in place in the game.')]:
    html+=f'<section><h2>{title}</h2><p>{caption}</p><a href="{file}"><img src="{file}" alt="{title}"></a></section>'
(OUT/'index.html').write_text(html,encoding='utf-8')
print(json.dumps([{'file':c['file'],'frames':c['gif_frames'],'ms':c['total_ms'],'bytes':c['bytes']} for c in receipt['clips']]))
