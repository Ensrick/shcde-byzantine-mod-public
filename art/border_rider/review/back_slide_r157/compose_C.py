import json,hashlib
from pathlib import Path
from PIL import Image,ImageDraw
O=Path(__file__).resolve().parent;m=json.loads((O/'native_render_C.json').read_bytes());sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
for kind,(w,h) in {'full':(320,520),'close':(400,540)}.items():
 frames=[]
 for f in range(691,811,3):
  out=Image.new('RGB',(w*3,h+30),(165,165,165));d=ImageDraw.Draw(out)
  for i,view in enumerate(('right','rear','front_quarter')):
   row=next(r for r in m['frames'] if r['frame']==f and r['view']==view and r['kind']==kind);p=O/row['file'];assert sha(p)==row['sha256'];im=Image.open(p).convert('RGBA');out.paste(im,(i*w,30),im);d.text((i*w+8,9),view.replace('_',' ')+' | '+format((f-691)/30,'.1f')+'s',fill=(8,8,8))
  frames.append(out)
 dest=O/('forward_shoot_'+kind+'_C.gif');assert not dest.exists();frames[0].save(dest,save_all=True,append_images=frames[1:],duration=100,loop=0,disposal=2,optimize=False);g=Image.open(dest);assert g.n_frames==40
 for i,view in enumerate(('right','rear','front_quarter')):
  sheet=Image.new('RGB',(1600,1080),(165,165,165));d=ImageDraw.Draw(sheet)
  for n in range(40):
   g.seek(n);im=g.convert('RGB').crop((i*w,30,(i+1)*w,h+30)).resize((160,230),Image.Resampling.LANCZOS);x=n%10*160;y=n//10*270;sheet.paste(im,(x,y+25));d.text((x+4,y+5),str(n)+' | '+format(n/10,'.1f')+'s',fill=(8,8,8))
  sheet.save(O/('forward_'+view+'_'+kind+'_decoded_C.jpg'),quality=96)
 if kind=='close':
  phase=Image.new('RGB',(w*3,(h+30)*4),(165,165,165))
  for i,n in enumerate((0,10,20,35)):phase.paste(frames[n],(0,(h+30)*i))
  phase.save(O/'forward_shoot_close_phases_C.jpg',quality=96)
print('Two complete40-frame native review GIFs and six decoded view sheets saved.')
