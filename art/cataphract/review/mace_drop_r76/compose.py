"""Encode complete native review; backgrounds, labels and layouts only."""
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
import json,hashlib,subprocess,argparse
import imageio_ffmpeg
H=Path(__file__).resolve().parent;W=H/'_work'
font=ImageFont.truetype('C:/Windows/Fonts/arial.ttf',15)
VIEWS=['round_ordinary_game','kite_arrow_game','kite_arrow_right']
def native(path):
 im=Image.open(path).convert('RGBA');back=Image.new('RGBA',im.size,(44,46,50,255));back.alpha_composite(im);return back.convert('RGB')
def label(im,name):ImageDraw.Draw(im).text((12,12),'Mace death / '+name.replace('_',' '),font=font,fill='white')
parser=argparse.ArgumentParser();parser.add_argument('--view',choices=VIEWS);args=parser.parse_args();media=[]
for name in ([args.view] if args.view else VIEWS):
 files=sorted((W/'renders'/name).glob('p*.png'));assert len(files)==97
 frames=[native(p) for p in files]
 for im in frames:label(im,name)
 gif=H/(name+'.gif');frames[0].save(gif,save_all=True,append_images=frames[1:],duration=50,loop=0,disposal=2)
 video=H/(name+'.mp4');cmd=[imageio_ffmpeg.get_ffmpeg_exe(),'-y','-loglevel','error','-f','rawvideo','-pixel_format','rgb24','-video_size','480x480','-framerate','20','-i','pipe:0','-an','-c:v','libx264','-threads','2','-crf','20','-pix_fmt','yuv420p','-movflags','+faststart',str(video)]
 proc=subprocess.Popen(cmd,stdin=subprocess.PIPE)
 for im in frames:proc.stdin.write(im.tobytes())
 proc.stdin.close();assert proc.wait()==0
 for path in [gif,video]:media.append({'path':path.name,'sha256':hashlib.sha256(path.read_bytes()).hexdigest(),'frames':97,'fps':20})
if args.view:
 (H/('media_receipt_'+args.view+'.json')).write_text(json.dumps({'scene_sha256':json.loads((H/'scene_receipt.json').read_text())['scene_sha256'],'media':media,'scope':'One complete native view; other views pending.'},indent=2)+'\n',encoding='utf-8')
 print('One complete native view ready',args.view);raise SystemExit(0)
pair=[]
for a,b in zip(sorted((W/'renders'/VIEWS[0]).glob('p*.png')),sorted((W/'renders'/VIEWS[1]).glob('p*.png'))):
 im=Image.new('RGB',(960,480),(44,46,50));im.paste(native(a),(0,0));im.paste(native(b),(480,0));draw=ImageDraw.Draw(im);draw.text((12,12),'Mace / ordinary / round shield',font=font,fill='white');draw.text((492,12),'Mace / horse arrow / kite shield',font=font,fill='white');pair.append(im)
pair[0].save(H/'mace_deaths.gif',save_all=True,append_images=pair[1:],duration=50,loop=0,disposal=2)
media.append({'path':'mace_deaths.gif','sha256':hashlib.sha256((H/'mace_deaths.gif').read_bytes()).hexdigest(),'frames':97,'fps':20})
phases=[1,13,17,33,49,73,193];names=['round_ordinary_opposite','kite_arrow_opposite'];sheet=Image.new('RGB',(7*240,2*266),(44,46,50));d=ImageDraw.Draw(sheet)
for row,name in enumerate(names):
 for col,f in enumerate(phases):
  x=col*240;y=row*266;sheet.paste(native(W/'renders'/name/f'p{f:03d}.png').resize((240,240),Image.Resampling.LANCZOS),(x,y+26));d.text((x+4,y+3),name+' / '+str(f),font=font,fill='white')
sheet.save(H/'contact_angles.jpg',quality=94);media.append({'path':'contact_angles.jpg','sha256':hashlib.sha256((H/'contact_angles.jpg').read_bytes()).hexdigest(),'scope':'Additional opposite camera/contact phases for both families.'})
(H/'media_receipt.json').write_text(json.dumps({'scene_sha256':json.loads((H/'scene_receipt.json').read_text())['scene_sha256'],'media':media,'processing':'Native RGBA compositing/backgrounds/titles/layouts/encoding only, no generated/postpainted model pixels.'},indent=2)+'\n',encoding='utf-8')
print('Complete mace death native media ready')
