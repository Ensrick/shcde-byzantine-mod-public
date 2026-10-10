"""Fixed-palette GIF and exact RGB/APNG review; inspect every decoded frame."""
import json,hashlib,shutil
from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw
own=Path(__file__).resolve().parent;root=Path('C:/CodexArtBackups/lord-varangian/shoulder_legs_r25');dest=Path('C:/Users/danjo/Downloads/Lord_Shoulder_And_Legs_R25');dest.mkdir(exist_ok=True);sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
def palettes(path):
 b=path.read_bytes();assert b[:3]==b'GIF';pos=13;used=[];global_palette=None
 if b[10]&128:
  size=3*2**((b[10]&7)+1);global_palette=b[pos:pos+size];pos+=size
 while pos<len(b):
  marker=b[pos];pos+=1
  if marker==59:break
  if marker==33:pos+=1
  elif marker==44:
   flags=b[pos+8];pos+=9;p=global_palette
   if flags&128:
    size=3*2**((flags&7)+1);p=b[pos:pos+size];pos+=size
   used.append(hashlib.sha256(p).hexdigest());pos+=1
  else:raise AssertionError(('Unexpected GIF block',marker,pos))
  while b[pos]:size=b[pos];pos+=1+size
  pos+=1
 return used
fit=json.loads((root/'native_v1/report.json').read_text());actor=json.loads((root/'actor_audit_v1/audit.json').read_text());cloth=json.loads((root/'cloth_audit_v1/audit.json').read_text());assert fit['candidate_sha256']==cloth['candidate_sha256'];images={}
for view in ['quarter','side']:
 folder=root/('loop_'+view+'_v1');paths=sorted(folder.glob('frame_*.png'));assert len(paths)==60;assert json.loads((folder/'receipt.json').read_text())['candidate_sha256']==fit['candidate_sha256'];images[view]=[Image.open(p).convert('RGB') for p in paths]
sample=Image.new('RGB',(2400,810))
for i,im in enumerate(images['quarter']+images['side']):sample.paste(im.resize((120,135)),(i%20*120,i//20*135))
palette=sample.quantize(colors=256,method=Image.Quantize.MEDIANCUT);media={};dur_gif=[round((i+1)*1000/30/10)*10-round(i*1000/30/10)*10 for i in range(60)];dur_png=[(i+1)*1000/30-i*1000/30 for i in range(60)]
for view,ims in images.items():
 quant=[im.quantize(palette=palette,dither=Image.Dither.NONE) for im in ims];gif=dest/(view+'.gif');quant[0].save(gif,save_all=True,append_images=quant[1:],duration=dur_gif,loop=0,disposal=2,optimize=False);assert len(set(palettes(gif)))==1
 apng=dest/(view+'_full_RGB.png');ims[0].save(apng,save_all=True,append_images=ims[1:],duration=dur_png,loop=0,disposal=0,blend=0);decoded=Image.open(apng);dg=Image.open(gif);assert decoded.n_frames==60 and dg.n_frames==60;errors=[]
 for i,im in enumerate(ims):
  decoded.seek(i);dg.seek(i);a=np.asarray(im);assert np.array_equal(a,np.asarray(decoded.convert('RGB'))),('APNG pixels changed',view,i);errors.append(float(np.abs(a.astype(float)-np.asarray(dg.convert('RGB')).astype(float)).mean()))
 assert max(errors)<2,('Excessive transport color error',view,max(errors))
 sheet=Image.new('RGB',(1920,2320),(35,35,35));draw=ImageDraw.Draw(sheet)
 for i,im in enumerate(ims):
  x=i%8*240;y=i//8*290;sheet.paste(im.resize((230,259)),(x+5,y+25));draw.text((x+5,y+5),str(240+2*i),fill='white')
 sp=dest/(view+'_all_frames.png');sheet.save(sp);paths=sorted((root/('loop_'+view+'_v1')).glob('frame_*.png'));media[view]=dict(gif=str(gif),gif_sha256=sha(gif),full_rgb_apng=str(apng),full_rgb_apng_sha256=sha(apng),sheet=str(sp),sheet_sha256=sha(sp),frames=60,fps=30,gif_unique_palettes=1,maximum_gif_rgb_error=max(errors),apng_all_frames_pixel_exact=True,render_hashes={p.name:sha(p) for p in paths})
for p in (root/'stills_v1').glob('*.png'):shutil.copy2(p,dest/p.name)
shutil.copy2(root/'defaults_v1/default_legs.png',dest/'default_legs.png')
for p in own.glob('*.py'):p.write_bytes(p.read_bytes().replace(b'\r\n',b'\n'))
old=Path('C:/Users/danjo/Downloads/Lord_Left_Shoulder_R24/left_quarter.gif');old_palettes=len(set(palettes(old)));assert old_palettes>1,'Must reproduce old changing-palette packaging'
report=dict(status='PROPOSED; author shoulder/arm/cape/leg review pending',native=fit,actor_audit=actor,cloth_audit=cloth,packaging_regression=dict(source=str(old),source_sha256=sha(old),source_distinct_palettes=old_palettes,candidate_distinct_palettes=1),media=media,recipes={p.name:sha(p) for p in own.glob('*.py')},limits='Actual saved walking cycle only, no other actions or complete anatomical/cloth certification. Raw native replay is retained; author judges natural flow and remaining seam contacts.',installation='No sprite export/install/game launch/desktop control.')
(own/'PROPOSED_REVIEW.json').write_text(json.dumps(report,indent=2)+'\n');shutil.copy2(own/'PROPOSED_REVIEW.json',dest/'Review.json');print('Actual fixed-color review package',dest,'old palettes',old_palettes)
