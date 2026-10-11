import json,hashlib
from pathlib import Path
from PIL import Image,ImageDraw
O=Path(__file__).resolve().parent;sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest();files=[]
for ident in ('standing_aim_0','standing_aim_3','standing_aim_4'):
 for mode in ('','_full'):
  manifest=json.loads((O/(ident+'_render_D'+mode+'.json')).read_bytes());frames=[];times=sorted({r['frame'] for r in manifest['frames']});w,h=(320,460) if mode else (500,600)
  for f in times:
   canvas=Image.new('RGB',(3*w,h+30),(165,165,165));draw=ImageDraw.Draw(canvas)
   for i,view in enumerate(('right','rear','front_quarter')):
    row=next(r for r in manifest['frames'] if r['view']==view and r['frame']==f);p=O/row['file'];assert sha(p)==row['sha256'];im=Image.open(p).convert('RGBA');assert im.size==(w,h);canvas.paste(im,(w*i,30),im);draw.text((w*i+8,9),view.replace('_',' ').title()+' | '+format((f-691)/30,'.2f')+' s',fill=(15,15,15))
   frames.append(canvas)
  if mode:
   dest=O/(ident+'_gravity_sling.gif');frames[0].save(dest,save_all=True,append_images=frames[1:],duration=100,loop=0,optimize=False,disposal=2);decoded=Image.open(dest);assert decoded.n_frames==40;assert sum((decoded.seek(i) or decoded.info['duration']) for i in range(40))==4000
   files.append({'file':dest.name,'sha256':sha(dest),'frames':40,'duration_ms':4000,'source_sha256':manifest['source_sha256']})
   for i,view in enumerate(('right','rear','front_quarter')):
    sheet=Image.new('RGB',(1600,1080),(165,165,165));draw=ImageDraw.Draw(sheet)
    for n in range(40):
     decoded.seek(n);im=decoded.convert('RGB').crop((w*i,30,w*(i+1),h+30)).resize((160,230),Image.Resampling.LANCZOS);x=n%10*160;y=n//10*270;sheet.paste(im,(x,y+25));draw.text((x+4,y+5),str(n)+' | '+format(n/10,'.1f')+' s',fill=(15,15,15))
    path=O/(ident+'_'+view+'_decoded.jpg');sheet.save(path,quality=94);files.append({'file':path.name,'sha256':sha(path),'source_sha256':manifest['source_sha256']})
  else:
   sheet=Image.new('RGB',(3*w,(h+30)*len(frames)),(165,165,165))
   for j,im in enumerate(frames):sheet.paste(im,(0,j*(h+30)))
   dest=O/(ident+'_sling_close.jpg');sheet.save(dest,quality=95);files.append({'file':dest.name,'sha256':sha(dest),'source_sha256':manifest['source_sha256']})
(O/'media_manifest.json').write_text(json.dumps({'schema':'r153-native-review/1','operations':'Native PNG compositing on gray, labels and decoded-frame sheets; no painting','files':files},indent=2)+'\n',encoding='utf-8')
