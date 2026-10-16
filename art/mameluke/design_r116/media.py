"""Lossless review delivery, pixel verification, and explicitly owned PNG cleanup."""
from pathlib import Path
import hashlib,json
import numpy as np
from PIL import Image,ImageDraw
def sha(path):
 with Path(path).open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def equal(a,b):
 a=np.asarray(a.convert('RGBA'));b=np.asarray(b.convert('RGBA'));return np.array_equal(a[:,:,3],b[:,:,3]) and np.array_equal(a[:,:,:3][a[:,:,3]>0],b[:,:,:3][a[:,:,3]>0])
def still(src,dest):
 dest=Path(dest);dest.parent.mkdir(parents=True,exist_ok=True)
 with Image.open(src) as im:
  im=im.convert('RGBA');assert int((np.asarray(im)[:,:,3]>10).sum())>=100,('Empty native review render',src);im.save(dest,lossless=True,exact=True,method=4)
  with Image.open(dest) as actual:assert equal(im,actual),dest
 return {'path':str(dest),'sha256':sha(dest),'source_sha256':sha(src)}
def clip(rows,dest,durations):
 dest=Path(dest);dest.parent.mkdir(parents=True,exist_ok=True);frames=[Image.open(r['path']).convert('RGBA') for r in rows]
 try:
  assert len(frames)==len(durations);assert all(int((np.asarray(frame)[:,:,3]>10).sum())>=100 for frame in frames),'Empty native review frame';frames[0].save(dest,save_all=True,append_images=frames[1:],duration=durations,loop=0,lossless=True,exact=True,method=4)
  with Image.open(dest) as actual:
   # WebP may merge adjacent identical frames; compare the complete timed stream.
   timeline=[];elapsed=0
   for i in range(actual.n_frames):actual.seek(i);timeline.append((elapsed,actual.convert('RGBA').copy()));elapsed+=actual.info['duration']
   assert elapsed==sum(durations),(dest,elapsed,sum(durations));t=0;j=0
   for expected,duration in zip(frames,durations):
    while j+1<len(timeline) and timeline[j+1][0]<=t:j+=1
    assert equal(expected,timeline[j][1]),(dest,t);t+=duration
  return {'path':str(dest),'sha256':sha(dest),'source_frames':len(frames),'duration_ms':sum(durations),'lossless_pixel_verified':True}
 finally:
  for frame in frames:frame.close()
def sheet(rows,dest,columns=8,tile=180):
 dest=Path(dest);dest.parent.mkdir(parents=True,exist_ok=True);im=Image.new('RGB',(columns*tile,((len(rows)+columns-1)//columns)*(tile+25)),(42,46,51));draw=ImageDraw.Draw(im)
 for i,row in enumerate(rows):
  with Image.open(row['path']) as original:
   original=original.convert('RGBA');original.thumbnail((tile,tile),Image.Resampling.LANCZOS);x=(i%columns)*tile+(tile-original.width)//2;y=(i//columns)*(tile+25);im.paste(original,(x,y),original);draw.text(((i%columns)*tile+4,y+tile+3),row.get('label',str(row.get('frame',i))),fill='white')
 im.save(dest,lossless=True,method=4);return {'path':str(dest),'sha256':sha(dest),'presentation_only':'Native source pixels resized on dark contact sheet; no model recoloring or correction.'}
def cleanup(rows,review,receipt):
 root=Path(review).resolve();removed=[]
 for row in rows:
  p=Path(row['path']).resolve();assert p.is_relative_to(root) and p.suffix.lower()=='.png' and not p.is_symlink(),p;assert sha(p)==row['sha256'],p;removed.append({'path':str(p),'sha256':row['sha256']})
 Path(receipt).write_text(json.dumps({'verified_removed_intermediates':removed,'only_owned_generated_pngs':True},indent=2)+'\n')
 for row in removed:Path(row['path']).unlink()
