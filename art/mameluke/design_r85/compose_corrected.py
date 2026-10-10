"""Compose unchanged native PNGs for practical full-model and armor review."""
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
import json,hashlib,numpy as np
H=Path(__file__).resolve().parent;O=Path(json.loads((H/'intake.json').read_text())['output']);R=json.loads((H/'corrected_render_receipt.json').read_text());sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
font=ImageFont.truetype('C:/Windows/Fonts/arial.ttf',19);small=ImageFont.truetype('C:/Windows/Fonts/arial.ttf',15);bg=(240,236,227)
all_bounds=[]
for tag in ['lamellar','scale']:
 for i in range(8):
  bounds=Image.open(O/'review'/tag/f'view_{i}.png').getchannel('A').getbbox();assert bounds;all_bounds.append(bounds)
full_crop=(max(0,min(b[0] for b in all_bounds)-16),max(0,min(b[1] for b in all_bounds)-16),min(640,max(b[2] for b in all_bounds)+16),min(640,max(b[3] for b in all_bounds)+16))
def paste(canvas,path,box):
 im=Image.open(path).convert('RGBA')
 if path.name.startswith('view_'):im=im.crop(full_crop)
 im.thumbnail((box[2],box[3]),Image.Resampling.LANCZOS);canvas.paste(im,(box[0]+(box[2]-im.width)//2,box[1]+(box[3]-im.height)//2),im)
for row in R['rows']:assert sha(row['file'])==row['sha256']
made=[]
for label,file in [('front','scale_mail_front_comparison.jpg'),('back','scale_mail_back_comparison.jpg')]:
 img=Image.new('RGB',(1280,688),bg);d=ImageDraw.Draw(img)
 for i,(tag,title) in enumerate([('lamellar','Current lamellar'),('scale','New scale mail')]):
  d.text((20+i*640,14),title,font=font,fill='#25211c');paste(img,O/'review'/tag/f'detail_{label}.png',(i*640,40,640,640))
 dest=H/file;img.save(dest,quality=94);made.append(dest)
for tag in ['lamellar','scale']:
 img=Image.new('RGB',(1280,704),bg);d=ImageDraw.Draw(img)
 for i in range(8):
  x=(i%4)*320;y=(i//4)*352;d.text((x+12,y+8),f'{tag.title()} — facing {i} / {i*45}°',font=small,fill='#25211c');paste(img,O/'review'/tag/f'view_{i}.png',(x,y+30,320,320))
 dest=H/f'{tag}_eight_facings.jpg';img.save(dest,quality=94);made.append(dest)
img=Image.new('RGB',(1280,690),bg);d=ImageDraw.Draw(img)
for i,(tag,title) in enumerate([('lamellar','Current lamellar'),('scale','New scale mail')]):
 d.text((20+i*640,14),title,font=font,fill='#25211c');paste(img,O/'review'/tag/'view_1.png',(i*640,40,640,640))
dest=H/'scale_mail_mounted_comparison.jpg';img.save(dest,quality=94);made.append(dest)
pixels=[]
for tag in ['lamellar','scale']:
 p=O/'review'/tag/'view_1.png';im=Image.open(p).convert('RGBA');rgba=np.array(im);used=rgba[:,:,3]>64;assert used.any();assert not(used[0].any() or used[-1].any() or used[:,0].any() or used[:,-1].any()),'Full model cropped'
 im.thumbnail((160,160),Image.Resampling.LANCZOS);pixels.append(im)
native=Image.new('RGB',(1000,380),bg);d=ImageDraw.Draw(native)
for i,(tag,im) in enumerate(zip(['Lamellar','Scale mail'],pixels)):
 x=i*500;d.text((x+10,8),tag,font=font,fill='#25211c');native.paste(im,(x+10,65),im);big=im.resize((320,320),Image.Resampling.NEAREST);native.paste(big,(x+180,30),big)
dest=H/'small_scale_readability.jpg';native.save(dest,quality=94);made.append(dest)
(H/'media_receipt.json').write_text(json.dumps(dict(scene_sha256=R['scene_sha256'],source_sha256=R['source_sha256'],native_frames=len(R['rows']),outputs=[dict(file=str(p),sha256=sha(p),bytes=p.stat().st_size) for p in made],operations='Unchanged actual native render PNGs laid out and resized; no AI painting or raster team recoloring. Small-scale image is a 160px review thumbnail, not an exported game sprite.',author_review='pending',installed=False),indent=2));print('R85 before/after media composed',len(made))
