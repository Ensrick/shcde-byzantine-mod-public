"""Inspect actual corrected sprite layers driven by the production C# selector.

Only layouts, native-pivot translations and illustrative owner tint are applied.
These clips test the export/playback integration, not new animation or live Unity.
"""
import hashlib,json,math,sys
from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw,ImageFont
O=Path(__file__).resolve().parent;R=O.parents[2];P=R/'art/border_rider/production/r164'
# correction_r164 is one level deeper than its runtime component.
R=O.parents[2];assert (R/'AGENTS.md').exists()
sha=lambda p:hashlib.file_digest(p.open('rb'),'sha256').hexdigest()
recipe_sha256=sha(Path(__file__))
planpath=O/'_work/playback_plan.json';plan=json.loads(planpath.read_bytes());BG=(48,49,49);FONT=ImageFont.load_default(size=16)
cache={};banks={};sources={}
def load(action):
 if action in banks:return banks[action]
 folder=P/'_work/finished'/action
 if not (folder/'frames.json').exists():return None
 m=json.loads((folder/'frames.json').read_bytes());raw=json.loads((P/'_work/raw'/action/'frames.json').read_bytes()) if (P/'_work/raw'/action/'frames.json').exists() else json.loads((P/'_work/standing_pilot'/action/'frames.json').read_bytes())
 data={(x['phase_index'],x['horse_facing']):x for x in m['frames']};anchor={(x['phase_index'],x['horse_facing']):np.array(x['seat_anchor_px']) for x in raw['frames']}
 banks[action]=(folder,m,data,anchor);return banks[action]
def image(action,phase,facing,layer):
 key=(action,phase,facing,layer)
 if key in cache:return cache[key]
 folder,m,data,anchors=load(action);item=data[(phase,facing)]['images'][layer];p=folder/item['path'];mp=folder/item['mask'];assert sha(p)==item['sha256'] and sha(mp)==item['mask_sha256']
 rgba=np.array(Image.open(p).convert('RGBA'));mask=np.array(Image.open(mp).convert('RGBA'))[:,:,0:1]/255.
 rgba[:,:,:3]=np.rint(rgba[:,:,:3]*((1-mask)+mask*np.array([.88,.17,.13]))).clip(0,255).astype('uint8');im=Image.fromarray(rgba);cache[key]=im;return im
def paired(v):
 action=v['action'];f=v['facing'];h=v['lower'];r=v['upper'];lo=image(action,h,f,'lower');up=image(action,r,f,'upper');anchors=load(action)[3];d=anchors[(h,f)]-anchors[(r,f)];dx,dy=round(d[0]),-round(d[1]);shift=Image.new('RGBA',up.size);shift.alpha_composite(up,(dx,dy));return Image.alpha_composite(lo,shift)
def tile(im,label,w=300,h=358):
 # Fixed source rectangle/scale for the complete loop, no per-pose recentering.
 assert w*264==(h-28)*240,'Preview layout must preserve native pixel aspect'
 im=im.crop((72,16,312,280)).resize((w,h-28),Image.Resampling.NEAREST);c=Image.new('RGB',(w,h),BG);c.paste(im,(0,28),im);ImageDraw.Draw(c).text((6,5),label,font=FONT,fill=(240,237,230));return c
def gif(frames,name):
 dest=O/(name+'.gif');samples=Image.new('RGB',(frames[0].width*4,frames[0].height),BG)
 for j in range(4):samples.paste(frames[round(j*(len(frames)-1)/3)],(j*frames[0].width,0))
 palette=samples.quantize(colors=256);enc=[f.quantize(palette=palette,dither=Image.Dither.NONE) for f in frames]
 durations=[round((i+1)*2.5)*10-round(i*2.5)*10 for i in range(len(enc))]
 enc[0].save(dest,save_all=True,append_images=enc[1:],duration=durations,loop=0,disposal=2,optimize=False)
 with Image.open(dest) as g:
  elapsed=0
  for i in range(g.n_frames):g.seek(i);g.load();elapsed+=g.info.get('duration',0)
  assert elapsed==1950,(name,elapsed)
 # Full decoded phase coverage, four readable panels per contact-sheet tile.
 for first in range(0,len(frames),26):
  c=Image.new('RGB',(1500,((min(26,len(frames)-first)+4)//5)*190),BG)
  for j,im in enumerate(frames[first:first+26]):
   q=im.copy();q.thumbnail((300,166));c.paste(q,((j%5)*300,j//5*190));ImageDraw.Draw(c).text(((j%5)*300+5,j//5*190+170),str(first+j),fill=(240,237,230))
  c.save(O/'_work'/(name+'_decoded_'+str(first)+'.jpg'),quality=94)
 return dict(file=dest.relative_to(R).as_posix(),sha256=sha(dest),duration_ms=elapsed,frames=len(frames))

media=[]
for bank in plan['banks']:
 action=bank['action'];b=load(action)
 if b is None:continue
 available={f for p,f in b[2]};frames=[]
 for f in bank['frames']:
  views=[v for v in f['views'] if v['facing'] in available];cols=4 if len(views)>1 else 1;rows=math.ceil(len(views)/cols);c=Image.new('RGB',(cols*300,rows*358),BG)
  for j,v in enumerate(views):c.paste(tile(paired(v),f"Facing {v['facing']} / horse {v['lower']} rider {v['upper']}"),((j%cols)*300,(j//cols)*358))
  frames.append(c)
 name=action+'_offset_'+str(bank['horseOffsetTicks']);media.append(gif(frames,name))

# Exact pivot attachment checks across every useful upper/native-gait pairing.
pairchecks=0;residual=0.
for action,(folder,m,data,anchors) in banks.items():
 phases=sorted({p for p,f in data});facings=sorted({f for p,f in data});lower=phases if action.startswith('standing') else sorted({x['lower'] for b in plan['banks'] if b['action']==action for f in b['frames'] for x in f['views'] if x['facing'] in facings})
 for f in facings:
  for h in lower:
   for u in phases:
    delta=anchors[(h,f)]-anchors[(u,f)];err=float(np.linalg.norm(delta-np.rint(delta)));residual=max(residual,err);assert err<=math.sqrt(.5)+1e-6;pairchecks+=1
 sources[action]=dict(finished_receipt_sha256=sha(folder/'frames.json'),facings=facings,source_sha256=m['input_sha256'],phase_count=len(phases))
report=dict(scope='Native sprite pilot with actual production ActionRouter counter plans; not installed or full-unit export',plan=planpath.relative_to(R).as_posix(),plan_sha256=sha(planpath),sources=sources,media=media,independent_anchor_pairs=pairchecks,max_integer_preview_rounding_error_px=residual,anchor_check_scope='Pivot translation math and image coverage only; not3D collision/cloth certification',upper_pivot_math='Unity keeps exact fractional anchor offset; GIF rounds nearest native pixel',team_tint='Illustrative red applied using actual3D mask; Unity palette/shader remains author QA',geometry_motion_edits=False,installed=False)
assert sha(Path(__file__))==recipe_sha256,'Composer changed while running'
report['recipe_sha256']=recipe_sha256
(O/'pilot_review.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf8');print('Prepared',len(media),'complete native-counter movies and',pairchecks,'independent anchor pair checks.',flush=True)
