"""Native-mask game palette; matched labels/layout, no bitmap paint or masking."""
from pathlib import Path
import json,numpy as np,hashlib
from PIL import Image,ImageDraw,ImageFont
H=Path(__file__).resolve().parent;R=H.parents[3];W=H/'_work';old=H.parent/'variant_palette_r113'
read=lambda p:json.loads(p.read_text(encoding='utf8'));sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
palette=read(old/'palette_checks.json')['palette'];font=ImageFont.truetype('C:/Windows/Fonts/arial.ttf',20);small=ImageFont.truetype('C:/Windows/Fonts/arial.ttf',17);rows=[]
def tint(folder,kind,finish,view,color):
 a=np.array(Image.open(folder/f'{kind}_{finish}_{view}_beauty.png').convert('RGBA'));m=np.array(Image.open(folder/f'{kind}_{finish}_{view}_mask.png').convert('RGBA'));assert np.array_equal(a[:,:,3],m[:,:,3])
 red=m[:,:,0:1].astype(float)/255;out=a.copy();out[:,:,:3]=np.rint(a[:,:,:3]*((1-red)+red*np.array(palette[color]))).clip(0,255).astype(np.uint8)
 assert np.array_equal(out[:,:,3],a[:,:,3]);return Image.fromarray(out)
def back(image):
 a=Image.new('RGBA',image.size,(44,46,50,255));a.alpha_composite(image);return a.convert('RGB')
def save(sheet,name):
 p=H/name;assert not p.exists();sheet.save(p,quality=95);rows.append({'path':p.relative_to(R).as_posix(),'sha256':sha(p)})
sheet=Image.new('RGB',(1800,1240),(44,46,50));draw=ImageDraw.Draw(sheet)
for c,view in enumerate(['front','unobstructed','quarter']):
 draw.text((c*600+10,10),view+' / before then fitted',font=font,fill='white')
 for r,stage in enumerate(['before','after']):sheet.paste(back(Image.open(W/stage/(view+'.png')).convert('RGBA')),(c*600,40+r*600))
save(sheet,'fit_before_after.jpg')
variants=[('lamellar','steel'),('lamellar','gilded'),('scale','steel'),('scale','gilded')]
sheet=Image.new('RGB',(2240,1360),(44,46,50));draw=ImageDraw.Draw(sheet)
for c,(kind,finish) in enumerate(variants):
 draw.text((c*560+10,10),kind.title()+' / '+finish,font=font,fill='white')
 for r,view in enumerate(['unit','detail']):sheet.paste(back(tint(W/'armor',kind,finish,view,'Red')),(c*560,40+r*660))
save(sheet,'armor_variants.jpg')
sheet=Image.new('RGB',(2240,700),(44,46,50));draw=ImageDraw.Draw(sheet)
for c,(kind,folder,caption) in enumerate([('lamellar',old/'_work/armor','Previous lamellar'),('lamellar',W/'armor','Adjusted lamellar'),('scale',old/'_work/armor','Previous scale'),('scale',W/'armor','Adjusted helmet / scale retained')]):
 draw.text((c*560+10,10),caption,font=small,fill='white');sheet.paste(back(tint(folder,kind,'gilded','detail','Red')),(c*560,40))
save(sheet,'gilded_before_after.jpg')
sheet=Image.new('RGB',(1120,700),(44,46,50));draw=ImageDraw.Draw(sheet)
for c,(folder,caption) in enumerate([(old/'_work/armor','Previous Black'),(W/'black_armor','Adjusted Black / 3D team material')]):
 draw.text((c*560+10,10),caption,font=small,fill='white');sheet.paste(back(tint(folder,'lamellar','steel','detail','Black')),(c*560,40))
save(sheet,'black_before_after.jpg')
sheet=Image.new('RGB',(1700,1240),(44,46,50));draw=ImageDraw.Draw(sheet)
for c,color in enumerate(palette):draw.text((220+c*180,25),color,font=small,fill='white')
for r,(kind,finish) in enumerate(variants):
 draw.text((10,95+r*290),kind.title()+' / '+finish,font=small,fill='white')
 for c,color in enumerate(palette):
  folder=W/'black_armor' if color=='Black' else W/'armor';sheet.paste(back(tint(folder,kind,finish,'detail',color)).resize((176,201),Image.Resampling.LANCZOS),(210+c*180,70+r*290))
save(sheet,'armor_all_team_colors.jpg')
(H/'appearance_media.json').write_text(json.dumps({'outputs':rows,'native_black_depth':.43,'fixed_native_palette':palette,'method':'Team remap via authored 3D mask. Black-only native material is rendered separately; all other palette values unchanged. Presentation JPEGs, no outline/image repair.'},indent=2)+'\n',encoding='utf8');print('R114 five source-matched fitting/finish/Black/color sheets composed.')
