"""Build immutable chronology/angle sheets as complete native actions finish."""
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
import json,hashlib
H=Path(__file__).resolve().parent;O=Path(json.loads((H/'TASK.json').read_text())['output']);Q=O/'qa';Q.mkdir(exist_ok=True);font=ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf',15)
def sha(p):
    with Path(p).open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def picture(p,size):
    im=Image.open(p).convert('RGBA');bg=Image.new('RGBA',im.size,(35,40,48,255));bg.alpha_composite(im);return bg.convert('RGB').resize(size,Image.Resampling.LANCZOS)
new=[]
for p in sorted(list(H.glob('*_fast_render.json'))+list(H.glob('*_tail_render.json'))):
    images=json.loads(p.read_text())['images']
    for aim in sorted(set(r['aim'] for r in images)):
        rows=[r for r in images if r['aim']==aim];assert len(rows)==127;case=rows[0]['style']+'_'+rows[0]['mode']+'_'+str(aim);receipt=Q/(case+'.json')
        if receipt.exists():continue
        assert all(sha(r['path'])==r['sha256'] for r in rows);streams=[]
        for weapon,view in [('lance','quarter'),('lance','back'),('saber','quarter')]:
            group=sorted([r for r in rows if r['kind']=='loop' and r['weapon']==weapon and r['view']==view],key=lambda r:r['index']);assert [r['index'] for r in group]==list(range(0,120,3));streams.append(group)
        sheet=Image.new('RGB',(1920,1872),(20,24,30));d=ImageDraw.Draw(sheet);d.text((8,6),case+' — complete4s chronology; lance quarter / lance rear / saber quarter',font=font,fill='white')
        for j in range(40):
            x=j%4*480;y=32+j//4*184
            for k,g in enumerate(streams):sheet.paste(picture(g[j]['path'],(160,160)),(x+k*160,y))
            d.text((x+4,y+163),f'{j:02} / {j/10:.1f}s',font=font,fill='white')
        timeline=Q/(case+'_timeline.jpg');assert not timeline.exists();sheet.save(timeline,quality=95);proof=[r for r in rows if r['kind']=='proof'];sheet=Image.new('RGB',(1280,736),(20,24,30));d=ImageDraw.Draw(sheet);d.text((8,6),case+' — full draw / six cameras / saber rear',font=font,fill='white')
        for j,r in enumerate(proof):
            x=j%4*320;y=32+j//4*352;sheet.paste(picture(r['path'],(320,320)),(x,y));d.text((x+5,y+324),r['weapon']+' / '+r['view'],font=font,fill='white')
        angles=Q/(case+'_angles.jpg');assert not angles.exists();sheet.save(angles,quality=95);receipt.write_text(json.dumps({'case':case,'timeline':str(timeline),'timeline_sha256':sha(timeline),'angles':str(angles),'angles_sha256':sha(angles),'native_images':rows,'scope':'All120 complete chronological loop images plus7 full-draw native angle/loadout proofs. Timeline panels160px; angle panels320px. Not realtime playback.'},indent=2)+'\n');new.append(case)
print(json.dumps({'new_complete_actions':new,'qa_receipts':len(list(Q.glob('*.json')))}))
