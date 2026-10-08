"""Compose source-paced idle and native-paced complete shot; decode every frame."""
import hashlib,json,sys
from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw,ImageFont
HERE=Path(__file__).resolve().parent;UNIT=HERE.parents[1]
ROOT=Path('D:/CodexArtReviews/sentinel_chained_shots_r76')
OLD=Path('D:/CodexArtReviews/sentinel_shooting_recovery_r73')
read=lambda p:json.loads(p.read_text());sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
def main():
 idle_blocks=()
 red=np.array(next(r['rgb'] for r in read(UNIT/'review/team_palette_r64/native_palette.json')['colours'] if r['index']==1))
 images={};bbox=None;audits=[]
 for block in ('draw_level','release_level',*idle_blocks):
  folder=ROOT/'final/pattern_1/finished'/block
  man=read(folder/'frames.json')
  for r in man['frames']:
   c=np.array(Image.open(folder/r['image']).convert('RGBA'));m=np.array(Image.open(folder/r['mask']).convert('RGBA'))
   assert np.array_equal(c[:,:,3],m[:,:,3])
   b=m[:,:,:1]/255;c[:,:,:3]=np.rint(c[:,:,:3]*((1-b)+b*red)).clip(0,255).astype(np.uint8)
   im=Image.fromarray(c);box=im.getbbox();assert box and 0<box[0]<box[2]<384 and 0<box[1]<box[3]<384
   bbox=box if bbox is None else (min(box[0],bbox[0]),min(box[1],bbox[1]),max(box[2],bbox[2]),max(box[3],bbox[3]))
   images[(block,r['phase']-1,r['facing'])]=im
  audits.append({'block':block,'frames':len(man['frames']),'mask_alpha_exact':True,'canvas_clipping':False,'evaluated_pose_error':max(r['render_evaluated_pose_error'] for r in man['frames'])})
 crop=(bbox[0]-6,bbox[1]-6,bbox[2]+6,max(250,bbox[3]+6));size=(round((crop[2]-crop[0])*1.75),round((crop[3]-crop[1])*1.75));cw=size[0]+12;ch=size[1]+34
 font=ImageFont.truetype('C:/Windows/Fonts/arial.ttf',14)
 def cell(im,label):
  out=Image.new('RGB',(cw,ch),(42,45,48));ImageDraw.Draw(out).text((6,6),label,font=font,fill='white')
  im=im.crop(crop).resize(size,Image.Resampling.NEAREST);out.paste(im,(6,28),im);return out
 def grid(block,p,idle=False):
  views=range(8) if idle else (3,1,2,7);cols=4 if idle else 2
  out=Image.new('RGB',(cw*cols,ch*2),(42,45,48))
  for i,f in enumerate(views):out.paste(cell(images[(block,p,f)],f'{block}: direction {f}'),(i%cols*cw,i//cols*ch))
  return out
 receipts=[]
 def encode(name,frames,durations,sheet_n=8):
  out=ROOT/(name+'.gif');frames[0].save(out,save_all=True,append_images=frames[1:],duration=durations,loop=0,optimize=False,disposal=2)
  gif=Image.open(out);decoded=[];total=0
  for i in range(gif.n_frames):gif.seek(i);decoded.append(gif.convert('RGB').copy());total+=gif.info['duration']
  assert total==sum(durations),(name,total,sum(durations))
  for start in range(0,len(decoded),sheet_n):
   ts=(gif.width//2,gif.height//2);cols=4 if sheet_n==8 else 2;rows=2
   sheet=Image.new('RGB',(ts[0]*cols,ts[1]*rows),(42,45,48))
   for j,im in enumerate(decoded[start:start+sheet_n]):sheet.paste(im.resize(ts,Image.Resampling.NEAREST),(j%cols*ts[0],j//cols*ts[1]))
   sheet.save(ROOT/f'{name}_decoded_{start+1:03}_{min(start+sheet_n,len(decoded)):03}.jpg',quality=96)
  receipts.append({'file':out.name,'sha256':sha(out),'duration_ms':total,'decoded_frames':len(decoded)})
 cycle=[('draw_level',p) for p in range(57)]+[('draw_level',56)]*3+[('release_level',p) for p in range(69)]
 sequence=[('draw_level',0)]*16+cycle*2+[('release_level',68)]*24
 encode('two_chained_shots_40fps',[grid(b,p) for b,p in sequence],[20 if i%2==0 else 30 for i in range(len(sequence))])
 grid('draw_level',0).save(ROOT/'archery_ready.png')
 # Show the actual recovery-to-next-retrieval join; no relaxed idle inserted.
 join=[('release_level',p) for p in range(45,69)]+[('draw_level',p) for p in range(24)]
 encode('shot_join_40fps',[grid(b,p) for b,p in join],[20 if i%2==0 else 30 for i in range(len(join))])
 report={'state':'complete_source_preview_pending_author','installed':False,'author_review':'pending',
  'two_native_shots_s':6.45,'ready_pose':'Reused R27 full-draw stance and pre-draw bow-arm hold','native_shot_s':3.225,'native_arrow_release_update':45,
  'shot_views':4,'new_draw_and_release':True,'per_shot_relaxed_idle':False,
  'outputs':receipts,'render_audits':audits,'remaining':'Other shooting heights and initial/final combat entry/exit; combat-ready native routing/full export, original-paced idle clock and exact-version live acceptance.'}
 (ROOT/'preview_receipt.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report))
if __name__=='__main__':main()
