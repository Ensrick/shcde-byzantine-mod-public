"""Read final atlas texels, show complete dig/fill, paints, facings and teams."""
import argparse,csv,hashlib,json
from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw,ImageFont
H=Path(__file__).resolve().parent;REPO=H.parents[2]
p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);a=p.parse_args();out=a.out.resolve();atlas=out/'atlas/Sentinel/body_archer';dest=out/'pixel_review';dest.mkdir(exist_ok=True)
read=lambda p:json.loads(p.read_text());sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
manifest=read(atlas/'manifest.json');rows={int(r['slot']):r for r in csv.DictReader((atlas/'frames.tsv').open(),delimiter='\t') if r['alt']=='0'}
palette=[r for r in read(H.parent/'review/team_palette_r64/native_palette.json')['colours'] if 1<=r['index']<=8];red=palette[0]['rgb'];cache={};images={};report=[]
font=ImageFont.truetype('C:/Windows/Fonts/arial.ttf',14)
def sprite(bank,phase,facing,rgb=red):
 slot=29952+bank*2048+phase*8+facing;r=rows[slot];pn=int(r['page']);page=manifest['pages'][pn]
 if pn not in cache:cache[pn]=(np.array(Image.open(atlas/page['name']).convert('RGBA')),np.array(Image.open(atlas/page['mask']).convert('RGBA')))
 x=int(r['x']);y=page['height']-int(r['y'])-int(r['h']);w=int(r['w']);h=int(r['h']);c=cache[pn][0][y:y+h,x:x+w].copy();m=cache[pn][1][y:y+h,x:x+w]
 assert np.array_equal(c[:,:,3],m[:,:,3]) and m[:,:,0].any();alpha=m[:,:,:1]/255;c[:,:,:3]=np.rint(c[:,:,:3]*((1-alpha)+alpha*np.array(rgb))).clip(0,255).astype(np.uint8)
 # Restore the exact packed ground pivot on a common preview canvas.
 im=Image.fromarray(c);canvas=Image.new('RGBA',(180,170));px=float(r['pivot_x'])*w;py=(1-float(r['pivot_y']))*h;canvas.alpha_composite(im,(round(90-px),round(145-py)));return canvas
def sheet(name,cells,columns):
 canvas=Image.new('RGB',(180*columns,192*((len(cells)+columns-1)//columns)),(42,45,48));d=ImageDraw.Draw(canvas)
 for i,(label,im) in enumerate(cells):x=i%columns*180;y=i//columns*192;canvas.paste(im,(x,y+22),im);d.text((x+3,y+3),label,font=font,fill='white')
 file=dest/name;canvas.save(file,quality=97);report.append({'file':name,'sha256':sha(file),'cells':len(cells)})
for bank in range(7):
 for phase in range(64):
  for facing in range(8):images[bank,phase,facing]=sprite(bank,phase,facing)
 # Two complete native cycles: forward dig and reverse fill, all directions.
 frames=[]
 for phase in list(range(64))+list(reversed(range(64))):
  canvas=Image.new('RGB',(720,384),(42,45,48));d=ImageDraw.Draw(canvas)
  for facing in range(8):x=facing%4*180;y=facing//4*192;im=images[bank,phase,facing];canvas.paste(im,(x,y+22),im);d.text((x+3,y+3),f'pattern{bank+1} p{phase+1:02} f{facing}',font=font,fill='white')
  frames.append(canvas)
 file=dest/f'pattern_{bank+1}_dig_fill.gif';frames[0].save(file,save_all=True,append_images=frames[1:],duration=[20,30]*64,loop=0,optimize=False,disposal=2)
 with Image.open(file) as gif:
  duration=0
  for n in range(gif.n_frames):gif.seek(n);gif.load();duration+=gif.info['duration']
  assert duration==3200
 report.append({'file':file.name,'sha256':sha(file),'duration_ms':duration,'native_poses':128,'facings':8})
 # Full body motion is identical across paints; sample all paints/facings.
 sheet(f'pattern_{bank+1}_spots.jpg',[(f'p{phase+1} f{facing}',images[bank,phase,facing]) for facing in range(8) for phase in (0,8,16,24,32,40,48,56)],8)
for start in range(0,64,16):sheet(f'complete_{start:02}_{start+15:02}.jpg',[(f'p{phase+1} f{facing}',images[0,phase,facing]) for facing in range(8) for phase in range(start,start+16)],16)
sheet('teams.jpg',[(f'pattern{bank+1} team{c["index"]}',sprite(bank,0,6,c['rgb'])) for bank in range(7) for c in palette],8)
write={'files':report,'atlas_sha256':sha(atlas/'manifest.json'),'decoded_frames':len(images),'all_masks_have_team_pixels':True,'alpha_matches':True,'pixels':'Final atlas, exact native tint and packed pivots; preview ground canvas only','full_cycle_dig_fill_ms':3200,'author_game_acceptance':'pending','agent_pixel_inspection':'pending'}
(out/'visual_review.json').write_text(json.dumps(write,indent=2)+'\n');print('R82 PIXEL REVIEW GENERATED',len(images),'final atlas frames')
