"""Lay out native pixels and source-timed loops; never paint unit/equipment pixels."""
import hashlib,json,math
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
O=Path(__file__).resolve().parent;R=O.parents[3]
sha=lambda p:hashlib.file_digest(p.open('rb'),'sha256').hexdigest()
BG=(52,51,48);FONT=ImageFont.load_default(size=18)
inputs=json.loads((O/'inputs.json').read_bytes());reports={};coverage={}
for row in inputs['actions']:
 p=O/(row['id']+'_render.json');d=json.loads(p.read_bytes());assert sha(R/d['source'])==d['source_sha256'];assert d['source_unchanged'];reports[row['id']]=d
 margins=[]
 for a in d['frames']:
  fp=O/a['file'];assert sha(fp)==a['sha256'];im=Image.open(fp).convert('RGBA');box=im.getchannel('A').getbbox();assert box,'Empty render'
  margins.append(min(box[0],box[1],im.width-box[2],im.height-box[3]))
 coverage[row['id']]=dict(native_frames=len(d['frames']),source_unchanged=True,minimum_alpha_margin_px=min(margins))

def tile(path,label,size=(420,490)):
 im=Image.open(path).convert('RGBA');im.thumbnail(size,Image.Resampling.LANCZOS)
 canvas=Image.new('RGB',(size[0],size[1]+28),BG);canvas.paste(im,((size[0]-im.width)//2,(size[1]-im.height)//2),im)
 ImageDraw.Draw(canvas).text((8,size[1]+4),label,font=FONT,fill=(242,239,230));return canvas

def path(d,view,i):return O/next(x['file'] for x in d['frames'] if x['view']==view and x['index']==i)
def encode(frames,durations,name):
 # One shared palette avoids frame-to-frame palette flicker. Source pixels only.
 sample=Image.new('RGB',(frames[0].width*4,frames[0].height),BG)
 for j in range(4):sample.paste(frames[round(j*(len(frames)-1)/3)],(j*frames[0].width,0))
 pal=sample.quantize(colors=256,method=Image.Quantize.MEDIANCUT)
 encoded=[f.quantize(palette=pal,dither=Image.Dither.NONE) for f in frames]
 dest=O/(name+'.gif');encoded[0].save(dest,save_all=True,append_images=encoded[1:],duration=durations,loop=0,disposal=2,optimize=False)
 with Image.open(dest) as gif:
  actual=[]
  for i in range(gif.n_frames):gif.seek(i);gif.load();actual.append(gif.info.get('duration',0))
 assert len(actual)==len(frames),(name,len(actual),len(frames))
 return dict(file=dest.relative_to(R).as_posix(),sha256=sha(dest),frames=len(frames),duration_ms=sum(actual),bytes=dest.stat().st_size)

media=[]
# Complete one-second thrusts, fixed whole-horse cameras, at original speed.
frames=[]
for i in range(20):
 c=Image.new('RGB',(1260,1036),BG)
 for j,key in enumerate(('medium','high','low')):
  for v,view in enumerate(('quarter','saddle_side')):c.paste(tile(path(reports[key],view,i),inputs['actions'][j]['label']+' / '+view.replace('_',' ')),(j*420,v*518))
 frames.append(c)
media.append(encode(frames,[50]*20,'thrusts'))
# Victory has a separate final review hold. Deaths hold the settled end one second.
for name,ids in [('victory',('cheer',)),('deaths',('death','arrow_death'))]:
 n=len(reports[ids[0]]['phases']);assert all(len(reports[k]['phases'])==n for k in ids)
 frames=[]
 for i in range(n):
  c=Image.new('RGB',(840,len(ids)*518),BG)
  for j,key in enumerate(ids):
   label=next(x['label'] for x in inputs['actions'] if x['id']==key)
   for v,view in enumerate(('quarter','saddle_side')):c.paste(tile(path(reports[key],view,i),label+' / '+view.replace('_',' ')),(v*420,j*518))
  frames.append(c)
 d=reports[ids[0]];times=[1000*(f-d['phases'][0])/d['source_fps'] for f in d['phases']]
 durations=[round(times[i+1]/10)*10-round(times[i]/10)*10 for i in range(n-1)]+[1000 if name=='deaths' else 500]
 media.append(encode(frames,durations,name))

# Reuse the actual approved native images. Each panel plays its own clock;
# this layout does not claim cross-action cloth joins or runtime transitions.
rec={x['id']:x for x in inputs['reuse']}
native={}
restbase=R/'art/border_rider/review/upright_rest_r137';d=json.loads((R/rec['relaxed']['native_frame_manifest']).read_bytes())['relaxed']
native['relaxed']=[restbase/p for p in d['frames'] if '/quarter/' in p]
for p in native['relaxed']:assert sha(p)==d['frames'][p.relative_to(restbase).as_posix()]
for key in ('attentive','movement'):
 mp=R/rec[key]['native_frame_manifest'];d=json.loads(mp.read_bytes());entries=[x for x in d['frames'] if x['view']=='quarter'];entries.sort(key=lambda x:x['time_s']);native[key]=[mp.parent/x['file'] for x in entries]
 for p,a in zip(native[key],entries):assert sha(p)==a['sha256']
frames=[]
for i in range(160):
 c=Image.new('RGB',(1260,518),BG)
 for j,(key,label,duration) in enumerate((('relaxed','Relaxed idle',160/15),('attentive','Attentive idle / spear up',320/30),('movement','Start - ride - stop',144/30))):
  k=min(len(native[key])-1,int((i/15%duration)*15+1e-6));c.paste(tile(native[key][k],label),(j*420,0))
 frames.append(c)
durations=[round((i+1)*1000/150)*10-round(i*1000/150)*10 for i in range(160)]
media.append(encode(frames,durations,'idles_and_riding'))

# Every displayed action/frame is inspected on native-rendered phase sheets.
proofs=[]
for key,d in reports.items():
 count=len(d['phases']);c=Image.new('RGB',(1440,1216),BG)
 for i in range(12):
  k=round(i*(count-1)/11)
  for j,view in enumerate(('quarter','saddle_side')):
   n=i*2+j;label=key+' '+str(round((d['phases'][k]-d['phases'][0])/d['source_fps'],2))+'s '+view
   c.paste(tile(path(d,view,k),label,(240,276)),((n%6)*240,(n//6)*304))
 dest=O/(key+'_phases.jpg');c.save(dest,quality=93);proofs.append(dict(file=dest.relative_to(R).as_posix(),sha256=sha(dest)))
# Decode every encoded frame to independent complete contact sheets for review.
for a in media:
 fp=R/a['file']
 with Image.open(fp) as gif:
  for begin in range(0,gif.n_frames,40):
   total=min(40,gif.n_frames-begin);c=Image.new('RGB',(1600,((total+7)//8)*180),BG)
   for j in range(total):
    gif.seek(begin+j);f=gif.convert('RGB');f.thumbnail((200,152));c.paste(f,((j%8)*200, (j//8)*180));ImageDraw.Draw(c).text(((j%8)*200+4,(j//8)*180+154),str(begin+j),fill=(240,237,228))
   p=O/'_work'/(fp.stem+'_decoded_'+str(begin)+'.jpg');c.save(p,quality=92)
out=dict(scope='Current complete non-shooting sources, no 3D changes; pending author review of propagated equipment.',inputs='inputs.json',inputs_sha256=sha(O/'inputs.json'),coverage=coverage,media=media,proofs=proofs,layout_only=True,drawings_or_sprite_edits=False,physics_rebaked=False,independent_runtime_clocks_tested=False,installed=False)
(O/'review_manifest.json').write_text(json.dumps(out,indent=2)+'\n',encoding='utf8')
print('Complete native source timing/media decoding verified.',json.dumps(coverage),flush=True)
