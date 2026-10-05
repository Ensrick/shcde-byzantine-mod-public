"""Package actual corrected renders with a consistent GIF palette."""
from pathlib import Path
import hashlib,json,sys
from PIL import Image,ImageDraw,ImageFont
ROOT=Path('D:/CodexArtBackups/lord-attack-r18/flicker_r19');sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
read=lambda p:json.loads(Path(p).read_text())
m=read(ROOT/'jacket_fix.json');audit=read(ROOT/'reopened_audit.json');scope=read(ROOT/'preservation_scope.json')
primary='--primary' in sys.argv
if primary:
 job=read(ROOT/'render_job.json');assert job['candidate_sha256']==m['candidate_sha256'] and job['script_sha256']==sha(Path(__file__).with_name('render_stable_jacket.py'))
 r=dict(candidate_sha256=job['candidate_sha256'],images={n:{str(f):sha(ROOT/'frames'/f'{n}_{f:03d}.png') for f in range(0,109,3)} for n in ['front','quarter','side']})
else:r=read(ROOT/'render_receipt.json')
assert sha(m['candidate'])==m['candidate_sha256']==r['candidate_sha256']==audit['candidate_sha256']==scope['candidate_sha256']
assert audit['all_30_actions_identical'] and audit['all_109_integer_rig_poses_and_weapon_transforms_identical'] and audit['nongold_body_polygons_preserved_within_2e_6_m']
out=ROOT/'review';out.mkdir(exist_ok=True);font=ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf',15);outputs={}
times=list(range(0,109,3));views=['front','quarter','side'] if primary else ['front','quarter','side','opposite','rear']
for n in views:assert set(r['images'][n])=={str(f) for f in times}
def load(n,f):
 p=ROOT/'frames'/f'{n}_{f:03d}.png';assert sha(p)==r['images'][n][str(f)];return Image.open(p).convert('RGB')
label='Lord attack — stable jacket; motion unchanged; review pending'
for group in ([('front','quarter','side')] if primary else [('front','quarter','side'),('opposite','rear')]):
 frames=[]
 for f in times:
  im=Image.new('RGB',(400*len(group),584),(29,31,34));d=ImageDraw.Draw(im);d.text((8,2),label,font=font,fill='white')
  for i,n in enumerate(group):im.paste(load(n,f),(400*i,44));d.text((400*i+8,23),f'{n} — frame {f}',font=font,fill='white')
  frames.append(im)
 # Use one palette for the complete cycle to avoid changing color quantization
 # on every frame. Original PNG colors/shaders remain available unchanged.
 samples=[frames[i].resize((frames[i].width//2,292)) for i in range(0,36,4)]
 sw=max(im.width for im in samples);palette_sheet=Image.new('RGB',(sw,292*len(samples)))
 for i,im in enumerate(samples):palette_sheet.paste(im,(0,292*i))
 palette=palette_sheet.quantize(colors=256,method=Image.Quantize.MEDIANCUT)
 indexed=[im.quantize(palette=palette,dither=Image.Dither.FLOYDSTEINBERG) for im in frames[:-1]]
 p=out/('attack_'+('_'.join(group))+'.gif');indexed[0].save(p,save_all=True,append_images=indexed[1:],duration=100,loop=0,optimize=False,disposal=2);outputs[p.name]=sha(p)
 check=Image.open(p);assert check.n_frames==36;duration=0
 for i in range(36):check.seek(i);duration+=check.info['duration']
 assert duration==3600
for n in views:
 im=Image.new('RGB',(1200,3*566),(29,31,34));d=ImageDraw.Draw(im)
 for i,f in enumerate([0,12,24,33,36,45,72,90,108]):
  x=(i%3)*400;y=(i//3)*566;im.paste(load(n,f),(x,y+26));d.text((x+8,y+3),f'{n} — frame {f}',font=font,fill='white')
 p=out/f'{n}_whole_action.jpg';im.save(p,quality=94);outputs[p.name]=sha(p)
(out/('primary_receipt.json' if primary else 'receipt.json')).write_text(json.dumps(dict(candidate_sha256=m['candidate_sha256'],outputs=outputs,playback_speed=1,duration_ms=3600,frames=36,sample_interval_frames=3,palette='one fixed palette per entire GIF',review_views=views,remaining_render_views=['opposite','rear'] if primary else [],author_approval=False,known_limitations=m['known_limitations']),indent=2))
print(str(out))
