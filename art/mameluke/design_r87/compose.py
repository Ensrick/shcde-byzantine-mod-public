from pathlib import Path
import json,hashlib
from PIL import Image,ImageDraw,ImageFont
H=Path(__file__).resolve().parent;S=json.loads((H/'scene_receipt.json').read_text());O=Path(S['scene']).parent/Path(S['scene']).stem
R=json.loads((H/'render_scene_receipt.json').read_text());sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
for r in R['rows']:assert sha(r['file'])==r['sha256']
assert len(R['rows'])==12
font=ImageFont.truetype('C:/Windows/Fonts/arial.ttf',20);small=ImageFont.truetype('C:/Windows/Fonts/arial.ttf',16);bg=(235,231,221)
def put(canvas,path,box,crop=None):
 im=Image.open(path).convert('RGBA');assert im.getchannel('A').getbbox()
 if crop:im=im.crop(crop)
 im.thumbnail((box[2],box[3]),Image.Resampling.LANCZOS);canvas.paste(im,(box[0]+(box[2]-im.width)//2,box[1]+(box[3]-im.height)//2),im)
frames=[Image.open(O/f'full_{k}.png').getchannel('A').getbbox() for k in range(8)];assert all(frames)
for k,b in enumerate(frames):assert b[0]>0 and b[1]>0 and b[2]<640 and b[3]<640,('cropped full model',k,b)
crop=(min(b[0] for b in frames)-10,min(b[1] for b in frames)-10,max(b[2] for b in frames)+10,max(b[3] for b in frames)+10)
out=[]
im=Image.new('RGB',(1280,760),bg);d=ImageDraw.Draw(im)
for j,k in enumerate([1,3]):d.text((j*640+18,14),'Complete Nordwar outfit — '+('front quarter' if j==0 else 'rear quarter'),font=font,fill='#24211d');put(im,O/f'full_{k}.png',(j*640,50,640,690),crop)
p=H/'full_scale_mounted.jpg';im.save(p,quality=94);out.append(p)
im=Image.new('RGB',(1280,920),bg);d=ImageDraw.Draw(im)
for j,k in enumerate([0,2,4,6]):
 x=(j%2)*640;y=(j//2)*460;d.text((x+18,y+12),['Rider front','Rider right side','Rider back','Rider left side'][j]+' — horse hidden for inspection',font=small,fill='#24211d');put(im,O/f'rider_{k}.png',(x,y+40,640,410))
p=H/'full_scale_rider_four_views.jpg';im.save(p,quality=94);out.append(p)
im=Image.new('RGB',(1440,880),bg);d=ImageDraw.Draw(im)
for k in range(8):
 x=(k%4)*360;y=(k//4)*440;d.text((x+12,y+12),f'Nordwar outfit — {k*45}°',font=small,fill='#24211d');put(im,O/f'full_{k}.png',(x,y+40,360,390),crop)
p=H/'full_scale_eight_facings.jpg';im.save(p,quality=94);out.append(p)
for k,label in [(0,'front'),(2,'side'),(4,'back')]:
 im=Image.new('RGB',(640,850),bg);ImageDraw.Draw(im).text((18,14),'Complete Nordwar outfit — rider '+label,font=font,fill='#24211d');put(im,O/f'rider_{k}.png',(0,45,640,800));p=H/f'full_scale_rider_{label}.jpg';im.save(p,quality=94);out.append(p)
# Matched source/candidate front proof, exact native camera and frame1.
original_row=json.loads((H.parent/'design_r86/render_final_scene_receipt.json').read_text(encoding='utf-8'))['rows'][8]
old=Path(original_row['file']);assert sha(old)==original_row['sha256']
im=Image.new('RGB',(1280,850),bg);d=ImageDraw.Draw(im)
for j,p,label in [(0,old,'Rejected R86 — reversed/partial outfit'),(1,O/'rider_0.png','R87 — full set, neck restored')]:
 d.text((j*640+15,14),label,font=small,fill='#24211d');put(im,p,(j*640,45,640,800))
p=H/'before_after_front.jpg';im.save(p,quality=94);out.append(p)
(H/'media_receipt.json').write_text(json.dumps(dict(scene_sha256=S['scene_sha256'],native_frames=12,outputs=[dict(file=str(p),sha256=sha(p)) for p in out],operations='Unpainted native Cycles renders on a neutral background. Common crop for full mounted views. Horse hidden only for labeled rider inspection views. No raster team-color edits.',author_review='pending',installed=False),indent=2));print('R87 actual complete outfit media composed',len(out))
