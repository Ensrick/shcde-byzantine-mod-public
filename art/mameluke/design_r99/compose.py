"""Native frame presentation only; no sprite recoloring or manual masks."""
from pathlib import Path
import json,hashlib,shutil
from PIL import Image,ImageDraw,ImageFont
H=Path(__file__).resolve().parent
OUT=Path('C:/Users/danjo/Downloads/Mameluke_R99_Scale_Attentive_Review')
OUT.mkdir(exist_ok=True)
font=ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf',16)
small=ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf',12)
BG=(35,38,44)
def base(path,size=None):
 im=Image.open(path).convert('RGBA')
 if size:im.thumbnail(size,Image.Resampling.LANCZOS)
 out=Image.new('RGB',im.size,BG);out.paste(im,mask=im.getchannel('A'));return out
rows=[]
for kind in ['idle']:
 bank=json.loads((H/(kind+'_loop_render_receipt.json')).read_text());proof=json.loads((H/(kind+'_probe_v2_render_receipt.json')).read_text())
 for r in bank['images']+proof['images']:
  with Path(r['path']).open('rb') as stream:assert hashlib.file_digest(stream,'sha256').hexdigest()==r['sha256']
  with Image.open(r['path']) as native:
   box=native.getchannel('A').getbbox();assert box and box[0]>=2 and box[1]>=2 and box[2]<=native.width-2 and box[3]<=native.height-2,('Actual rendered model cropped',r)
 frames=sorted({row['frame'] for row in bank['images']});lookup={(r['view'],r['frame']):r for r in bank['images']}
 seq=[]
 for f in frames:
  panel=Image.new('RGB',(840,452),BG);draw=ImageDraw.Draw(panel)
  for x,view,label in [(0,'game','Sprite camera'),(420,'side','Side view')]:
   panel.paste(base(lookup[(view,f)]['path']),(x,28));draw.text((x+12,5),label,font=font,fill=(225,227,232))
  draw.text((12,433),'Scale mail · '+('Attentive idle' if kind=='idle' else 'Slow walk')+' · source 40fps',font=small,fill=(190,194,201));seq.append(panel)
 # Shared complete-loop palette retains dark cloth/shadow values without flicker.
 atlas=Image.new('RGB',(840,452*len(seq)),BG)
 for i,im in enumerate(seq):atlas.paste(im,(0,452*i))
 palette=atlas.quantize(colors=224,method=Image.Quantize.MEDIANCUT)
 encoded=[im.quantize(palette=palette,dither=Image.Dither.NONE) for im in seq]
 durations=[50]*len(seq) if kind=='idle' else [20 if i%2==0 else 30 for i in range(len(seq))]
 assert sum(durations)==(3600 if kind=='idle' else 800)
 dest=OUT/(kind+'.gif');assert not dest.exists()
 encoded[0].save(dest,save_all=True,append_images=encoded[1:],duration=durations,loop=0,optimize=False,disposal=2)
 # Every decoded phase is inspected via a sheet; source native PNGs remain exact.
 for view in ['game','side']:
  sheet=Image.new('RGB',(8*168,((len(frames)+7)//8)*194),BG);draw=ImageDraw.Draw(sheet)
  for i,f in enumerate(frames):
   x=(i%8)*168;y=(i//8)*194;im=base(lookup[(view,f)]['path'],(168,168));sheet.paste(im,(x,y));draw.text((x+4,y+171),'f '+str(int(f)),font=small,fill=(214,216,222))
  sheet.save(OUT/(kind+'_'+view+'_phases.jpg'),quality=93)
 proofsheet=Image.new('RGB',(4*384,3*412),BG);draw=ImageDraw.Draw(proofsheet)
 for i,r in enumerate(proof['images']):
  x=(i//3)*384;y=(i%3)*412;proofsheet.paste(base(r['path'],(384,384)),(x,y));draw.text((x+10,y+387),r['view']+' · f '+str(r['frame']),font=small,fill=(220,223,230))
 proofsheet.save(OUT/(kind+'_angles.jpg'),quality=95)
 for view in ['game','side','back','front']:
  r=next(z for z in proof['images'] if z['view']==view);im=base(r['path']);im.save(OUT/(kind+'_'+view+'.png'))
 with Image.open(dest) as im:
  actual=[]
  for i in range(im.n_frames):im.seek(i);actual.append(im.info['duration'])
  assert sum(actual)==sum(durations)
  # Identical quantized phases may legitimately share one timed GIF frame.
  # Verify the actual decoded image at every original phase time instead.
  tick=0;decoded=0;boundary=actual[0]
  for expected,duration in zip(encoded,durations):
   while tick>=boundary:
    decoded+=1;boundary+=actual[decoded]
   im.seek(decoded)
   assert im.convert('RGB').tobytes()==expected.convert('RGB').tobytes(),('Decoded native phase changed',kind,tick)
   tick+=duration
 rows.append({'kind':kind,'gif':str(dest),'sha256':hashlib.file_digest(dest.open('rb'),'sha256').hexdigest(),'source_phases':len(frames),'decoded_gif_frames':len(actual),'decoded_phase_timeline_verified':True,'source_fps':40,'review_duration_ms':sum(actual),'review_sampling_fps':20 if kind=='idle' else 40,'gif_bytes':dest.stat().st_size,'scene_sha256':bank['scene_sha256']})
html='''<!doctype html><meta charset="utf-8"><title>Mameluke scale-mail attentive idle review</title>
<style>body{background:#23262c;color:#ddd;font:16px Segoe UI,Arial;margin:32px auto;max-width:1200px}img{max-width:100%;height:auto}p{line-height:1.5}a{color:#a9cfff}.stills{display:flex}.stills img{width:25%}details{margin:20px 0}h2{font-size:21px}</style>
<h1>Mameluke — approved scale mail, mounted motion</h1>
<p>R97 appearance kept: leather belts, armor-colored chest center with gold rim, matched shield and horse armor. Saber loadout. Full original horse cycles and coordinated rider motion transferred to the fitted scale assembly; original fingers, joint lengths/translations, equipment mounts and fitted head/neck protected; approved attentive torso/elbow posture transferred. Native Cycles review; pending your motion approval. Nothing exported or installed.</p>
<p>Attentive idle: 3.6 seconds, sampled at20fps from the40fps native source. Original horse idle and seated rider movement retained. This preserves the existing clip duration; live game selection is not tested here. The donor coat shown is a motion-review placeholder; the final coat palette is solid white, chestnut, dark brown, black and grey.</p>'''
for kind,title in [('idle','Attentive idle')]:
 html+=f'<h2>{title}</h2><img src="{kind}.gif"><div class="stills">'+''.join(f'<img src="{kind}_{v}.png">' for v in ['game','side','back','front'])+'</div>'
 html+=f'<details><summary>More angles and all native phases</summary><img src="{kind}_angles.jpg"><img src="{kind}_game_phases.jpg"><img src="{kind}_side_phases.jpg"></details>'
html+='<p>Next: lance carry and remaining scale actions, then the complete appearance/team-color gallery and mounted-bow checks before sprite export.</p>'
comparison=H/'_work/pose_comparison.jpg'
assert comparison.exists(),'Inspect before/after and unobstructed arm proof before composition'
shutil.copy2(comparison,OUT/'pose_comparison.jpg')
html+='<h2>Pose comparison and arm check</h2><p>Same camera and lighting. Top: relaxed. Middle: attentive. Bottom: attentive with shield hidden only to inspect the arm.</p><img src="pose_comparison.jpg">'
(OUT/'index.html').write_text(html,encoding='utf-8')
(H/'media_receipt.json').write_text(json.dumps({'output':str(OUT),'clips':rows,'background_only_composition':True,'no_artistic_model_recoloring':True,'gif_palette':'224-color shared presentation palette; source PNG/shaders unchanged','all_consumed_native_png_sha256_and_actual_alpha_bounds_verified':True,'author_review':'pending','installed':False},indent=2))
print(json.dumps(rows,indent=2))
