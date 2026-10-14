"""Encode and actually decode complete reviews, with compact ordered evidence pages."""
from pathlib import Path
import sys,json,hashlib
import numpy as np
from PIL import Image,ImageDraw
import imageio_ffmpeg
H=Path(__file__).resolve().parent;R=H.parents[4];sys.path.insert(0,str(H.parent))
from cpu_guard import bound_current_process
bound_current_process();read=lambda p:json.loads(p.read_text(encoding='utf8'));sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
rec=read(H/'render_receipt.json');assert len(rec['rows'])==153
clips=[];pages=[]
for view in ['front_arms','quarter','shoulder']:
 rows=[x for x in rec['rows'] if x['view']==view];assert len(rows)==51
 for row in rows:assert sha(R/row['path'])==row['sha256']
 images=[Image.open(R/x['path']).convert('RGB') for x in rows];out=H/f'shoulder_follow_{view}.mp4';assert not out.exists()
 writer=imageio_ffmpeg.write_frames(str(out),images[0].size,fps=20,codec='libx264',macro_block_size=16,output_params=['-crf','19','-preset','fast','-threads','1']);writer.send(None)
 for im in images[:-1]:writer.send(np.asarray(im))
 writer.close();reader=imageio_ffmpeg.read_frames(str(out),pix_fmt='rgb24');meta=next(reader);decoded=[Image.fromarray(np.frombuffer(x,np.uint8).reshape(meta['size'][1],meta['size'][0],3)) for x in reader];assert len(decoded)==50 and meta['size']==images[0].size and meta['fps']==20
 decoded.append(images[-1])
 for start in range(0,51,18):
  sheet=Image.new('RGB',(1320,720),(49,50,53));d=ImageDraw.Draw(sheet)
  for j,im in enumerate(decoded[start:start+18]):
   x=(j%6)*220;y=(j//6)*240;sheet.paste(im.resize((220,220),Image.Resampling.LANCZOS),(x,y+20));d.text((x+3,y+3),f'{(start+j)*.05:.2f}s'+(' native endpoint' if start+j==50 else ''),fill='white')
  p=H/f'{view}_decoded_{start:02d}.jpg';sheet.save(p,quality=95);pages.append({'path':p.relative_to(R).as_posix(),'sha256':sha(p),'view':view,'decoded_indices':[start,min(start+17,50)]})
 clips.append({'path':out.relative_to(R).as_posix(),'sha256':sha(out),'fps':20,'frames':50,'duration_seconds':2.5})
# Matched production-material close-ups of the known faulty upper shoulder.
sheet=Image.new('RGB',(900,980),(49,50,53));d=ImageDraw.Draw(sheet)
for row,frame in enumerate([20,40]):
 for col,(label,path) in enumerate([('Before',H/f'_work/probe/front_{frame:03d}.png'),('Corrected',H/f'_work/review/shoulder/{frame:03d}.png')]):
  im=Image.open(path).convert('RGB').resize((450,450),Image.Resampling.LANCZOS);sheet.paste(im,(col*450,row*490+40));d.text((col*450+10,row*490+10),f'{label}: {frame/40:.2f}s',fill='white')
sheet.save(H/'shoulder_before_after.jpg',quality=95)
(H/'media_receipt.json').write_text(json.dumps({'scene_sha256':rec['scene_sha256'],'clips':clips,'pages':pages,'before_after_sha256':sha(H/'shoulder_before_after.jpg'),'scope':'Complete native source action, actual decoded views; self-review/author acceptance separate'},indent=2)+'\n',encoding='utf8')
print('Shoulder: three complete2.5s movies,150 decoded frames and3 exact endpoints, nine review pages.')
