from pathlib import Path
import json,hashlib
from PIL import Image,ImageDraw,ImageFont
H=Path(__file__).resolve().parent;S=json.loads((H/'scene_receipt.json').read_text(encoding='utf-8'))
RR=json.loads((H/'render_receipt.json').read_text(encoding='utf-8'))
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
assert RR['scene_sha256']==S['scene_sha256'];assert len(RR['rows'])==7
rows={r['view']:r for r in RR['rows']}
for r in rows.values():
    assert sha(r['file'])==r['sha256'];im=Image.open(r['file']);b=im.getchannel('A').getbbox()
    assert b and b[0]>0 and b[1]>0 and b[2]<im.width and b[3]<im.height,('Cropped model',r['view'],b)
font=ImageFont.truetype('C:/Windows/Fonts/arial.ttf',19);small=ImageFont.truetype('C:/Windows/Fonts/arial.ttf',16)
bg=(235,231,221);outputs=[]
def put(im,p,box):
    q=Image.open(p).convert('RGBA');q.thumbnail(box[2:],Image.Resampling.LANCZOS)
    im.paste(q,(box[0]+(box[2]-q.width)//2,box[1]+(box[3]-q.height)//2),q)
def save(im,n):
    p=H/n;im.save(p,quality=94);outputs.append(dict(file=str(p),sha256=sha(p)))
for k in ['mounted_quarter','rider_front','rider_side','rider_back']:
    r=rows[k];w,h=r['resolution'];im=Image.new('RGB',(w,h+45),bg)
    label='Direct Cataphract fit — '+k.replace('_',' ')
    if k.startswith('rider_'):label+=' (horse hidden)'
    ImageDraw.Draw(im).text((14,12),label,font=small,fill='#24211d');put(im,r['file'],(0,45,w,h));save(im,k+'.jpg')
im=Image.new('RGB',(1440,660),bg);d=ImageDraw.Draw(im)
for j,k in enumerate(['rider_front','rider_side','rider_back']):
    d.text((j*480+12,14),'Direct source fit — '+k.replace('_',' '),font=small,fill='#24211d')
    put(im,rows[k]['file'],(j*480,45,480,600))
save(im,'rider_turnaround.jpg')
im=Image.new('RGB',(1280,1330),bg);d=ImageDraw.Draw(im)
for j,k in enumerate(['mounted_quarter','mounted_front','mounted_side','mounted_back']):
    x=j%2*640;y=j//2*665;d.text((x+12,y+14),k.replace('_',' ').title(),font=small,fill='#24211d')
    put(im,rows[k]['file'],(x,y+40,640,620))
save(im,'mounted_turnaround.jpg')
old=json.loads((H.parent/'design_r87/render_scene_receipt.json').read_text(encoding='utf-8'))
ref=next(r for r in old['rows'] if r['view']=='rider_0');assert sha(ref['file'])==ref['sha256']
assert rows['rider_front']['target']==[0,-.33,1.63] and rows['rider_front']['direction']==[0,1,-.10] and rows['rider_front']['ortho']==2.45
im=Image.new('RGB',(1280,850),bg);d=ImageDraw.Draw(im)
for j,p,label in [(0,ref['file'],'Rejected R87b — estimated raw donor fit'),(1,rows['rider_front']['file'],'R88 — exact fitted Cataphract outfit')]:
    d.text((j*640+14,14),label,font=small,fill='#24211d');put(im,p,(j*640,45,640,800))
save(im,'before_after_front.jpg')
(H/'media_receipt.json').write_text(json.dumps(dict(scene_sha256=S['scene_sha256'],native_frames=7,outputs=outputs,
    operations='Arrange exact native frames, neutral background and labels only. Original matched R87b front reused unchanged. No raster repaint or team mask edits.',author_review='pending',installed=False),indent=2),encoding='utf-8')
print('R88 native review composed',len(outputs))
