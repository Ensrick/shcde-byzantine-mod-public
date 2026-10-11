import json,os,hashlib
from pathlib import Path
from PIL import Image,ImageDraw
O=Path(__file__).resolve().parent;AIM=os.environ.get('R154_AIM','standing_aim_0');TRIAL=os.environ.get('R154_TRIAL','A');FULL=os.environ.get('R154_FULL','0')=='1';sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
SUFFIX=os.environ.get('R154_OUTPUT_SUFFIX','')
m=json.loads((O/(AIM+'_render_'+TRIAL+('_full' if FULL else '')+'.json')).read_bytes());w,h=m['size'];frames=[]
for f in sorted({r['frame'] for r in m['frames']}):
 canvas=Image.new('RGB',(w*3,h+30),(165,165,165));d=ImageDraw.Draw(canvas)
 for i,view in enumerate(('right','rear','front_quarter')):
  row=next(x for x in m['frames'] if x['frame']==f and x['view']==view);p=O/row['file'];assert sha(p)==row['sha256'];im=Image.open(p).convert('RGBA');canvas.paste(im,(i*w,30),im);d.text((i*w+8,9),view.replace('_',' ')+' | '+format((f-691)/30,'.2f')+' s',fill=(10,10,10))
 frames.append(canvas)
if FULL:
 dest=O/(AIM+'_secured'+SUFFIX+'.gif');assert not dest.exists();frames[0].save(dest,save_all=True,append_images=frames[1:],duration=100,loop=0,optimize=False,disposal=2);g=Image.open(dest);assert g.n_frames==40
 for view,i in zip(('right','rear','front_quarter'),range(3)):
  sheet=Image.new('RGB',(1600,1080),(165,165,165));d=ImageDraw.Draw(sheet)
  for n in range(40):
   g.seek(n);im=g.convert('RGB').crop((w*i,30,w*(i+1),h+30)).resize((160,230),Image.Resampling.LANCZOS);x=n%10*160;y=n//10*270;sheet.paste(im,(x,y+25));d.text((x+4,y+5),str(n)+' | '+format(n/10,'.1f')+' s',fill=(10,10,10))
  sheet.save(O/(AIM+'_'+view+'_decoded'+SUFFIX+'.jpg'),quality=94)
else:
 sheet=Image.new('RGB',(w*3,(h+30)*len(frames)),(165,165,165))
 for i,im in enumerate(frames):sheet.paste(im,(0,i*(h+30)))
 dest=O/(AIM+'_proof_'+TRIAL+'.jpg');sheet.save(dest,quality=95)
print(dest)
