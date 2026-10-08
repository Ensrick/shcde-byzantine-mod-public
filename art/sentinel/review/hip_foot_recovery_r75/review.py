"""Compose source-paced idle and native-paced complete shot; decode every frame."""
import hashlib,json,sys
from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw,ImageFont
HERE=Path(__file__).resolve().parent;UNIT=HERE.parents[1]
ROOT=Path('D:/CodexArtReviews/sentinel_hip_foot_recovery_r75')
OLD=Path('D:/CodexArtReviews/sentinel_shooting_recovery_r73')
read=lambda p:json.loads(p.read_text());sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
def main():
 idle_blocks=('relaxed',)
 red=np.array(next(r['rgb'] for r in read(UNIT/'review/team_palette_r64/native_palette.json')['colours'] if r['index']==1))
 images={};bbox=None;audits=[]
 for block in ('draw_level','release_level',*idle_blocks):
  folder=(OLD if block=='draw_level' else Path('D:/CodexArtReviews/sentinel_planted_recovery_r74') if block=='relaxed' else ROOT)/'final/pattern_1/finished'/block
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
 sequence=[('relaxed',0)]*12+[('draw_level',p) for p in range(57)]+[('draw_level',56)]*3+[('release_level',p) for p in range(69)]+[('relaxed',0)]*17
 encode('shot_complete_40fps',[grid(b,p) for b,p in sequence],[20 if i%2==0 else 30 for i in range(len(sequence))])
 for block in ():
  encode(block+'_eight_directions_8seconds',[grid(block,p,True) for p in range(64)],[120 if p%2==0 else 130 for p in range(64)],4)
  grid(block,0,True).save(ROOT/(block+'_eight_directions.png'))
 # Include a boot close-up at native timing for the full post-release return.
 feet=[]
 for p in range(45,69):
  canvas=Image.new('RGB',(840,420),(42,45,48))
  for i,f in enumerate((1,2)):
   im=images[('release_level',p,f)].crop((120,150,260,260)).resize((420,330),Image.Resampling.NEAREST)
   canvas.paste(im,(i*420,50),im)
  ImageDraw.Draw(canvas).text((6,8),f'Post-release return: {((p-45)/40):.3f}s',font=font,fill='white');feet.append(canvas)
 encode('return_feet_40fps',feet,[20 if i%2==0 else 30 for i in range(24)])
 report={'state':'complete_source_preview_pending_author','installed':False,'author_review':'pending',
  'idle_duration_s':8,'idle_phases':64,'native_shot_s':3.225,'native_arrow_release_update':45,
  'draw_reused_from':'Preserved R73 unchanged draw, four views','shot_views':4,'idle_context_facings':4,'unchanged_idle_preview':'D:/CodexArtReviews/sentinel_planted_recovery_r74/relaxed_eight_directions_8seconds.gif',
  'outputs':receipts,'render_audits':audits,'remaining':'Other shooting heights/alert entry, complete export/runtime cosmetic idle clock, installation and exact-version author live acceptance.'}
 (ROOT/'preview_receipt.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report))
if __name__=='__main__':main()
