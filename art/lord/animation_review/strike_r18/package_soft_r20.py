"""Native Cycles frames to compact review GIFs; no image generation or paintover."""
from pathlib import Path
import hashlib,json
from PIL import Image,ImageDraw,ImageFont
ROOT=Path('D:/CodexArtBackups/lord-attack-r20');sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
meta=json.loads((ROOT/'authoring_report.json').read_text());audit=json.loads((ROOT/'verification.json').read_text());r=json.loads((ROOT/'render_receipt.json').read_text())
assert sha(meta['candidate'])==meta['candidate_sha256']==r['candidate_sha256']==audit['candidate_sha256'];assert audit['measured_subset_passed']
views=['front','quarter','side','rear'];times=list(range(0,136,3));out=ROOT/'review';out.mkdir(exist_ok=True);font=ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf',14);outputs={}
def load(n,f):
 p=ROOT/'frames'/f'{n}_{f:03d}.png';assert sha(p)==r['images'][n][str(f)];return Image.open(p).convert('RGB')
for group in [('front','quarter','side'),('rear',)]:
 frames=[]
 for f in times:
  im=Image.new('RGB',(320*len(group),474),(29,31,34));d=ImageDraw.Draw(im);d.text((7,1),'Lord — softer crouched strike; author review pending',font=font,fill='white')
  for i,n in enumerate(group):im.paste(load(n,f),(320*i,42));d.text((320*i+7,21),f'{n} / {f/30:.1f}s',font=font,fill='white')
  frames.append(im)
 # Fixed palette spanning the complete animation. Give cloth colors explicit
 # sampling coverage so background/gold do not consume the whole GIF palette.
 sheet=Image.new('RGB',(frames[0].width,474*10))
 for i,j in enumerate(range(0,45,5)):sheet.paste(frames[j],(0,i*474))
 # Additional crop samples preserve the purple cloth and red sleeves.
 for i,n in enumerate(group):
  crop=load(n,0).crop((95,250,225,355)).resize((320,474));sheet.paste(crop,(320*i,9*474))
 palette=sheet.quantize(colors=256,method=Image.Quantize.MEDIANCUT)
 # Do not add an animated checker/noise pattern to otherwise smooth cloth.
 q=[im.quantize(palette=palette,dither=Image.Dither.NONE) for im in frames[:-1]]
 p=out/('attack_'+('_'.join(group))+'.gif');q[0].save(p,save_all=True,append_images=q[1:],duration=100,loop=0,optimize=False,disposal=2);outputs[p.name]=sha(p)
 check=Image.open(p);assert check.n_frames==45
for n in views:
 im=Image.new('RGB',(960,3*456),(29,31,34));d=ImageDraw.Draw(im)
 for i,f in enumerate([0,15,30,42,48,57,81,108,135]):
  x=i%3*320;y=i//3*456;im.paste(load(n,f),(x,y+24));d.text((x+7,y+2),f'{n} — frame {f}',font=font,fill='white')
 p=out/f'{n}_whole_action.jpg';im.save(p,quality=95);outputs[p.name]=sha(p)
(out/'receipt.json').write_text(json.dumps(dict(candidate_sha256=meta['candidate_sha256'],outputs=outputs,views=views,playback_duration_ms=4500,playback_speed=1,author_approval=False),indent=2));print(out)
