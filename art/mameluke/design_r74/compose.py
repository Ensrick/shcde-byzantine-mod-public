"""Fixed-scale three-angle review; composite native renders only."""
from pathlib import Path
import json,hashlib,sys
from PIL import Image,ImageDraw
import numpy as np
H=Path(__file__).resolve().parent;O=Path(json.loads((H/'intake.json').read_text())['output']);views=['game','right','back'];frames=list(range(1,145,2));sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
def native(loadout,view,f):
 im=Image.open(O/loadout/'review'/view/f'p{f:03d}.png').convert('RGBA');bg=Image.new('RGBA',im.size,'#f0ece4');bg.alpha_composite(im);return bg.convert('RGB')
def make_sheets(loadout):
 sheets=[]
 for view in views:
  for offset in range(0,72,24):
   sheet=Image.new('RGB',(1080,1770),'#f0ece4');d=ImageDraw.Draw(sheet)
   for j,f in enumerate(frames[offset:offset+24]):
    x=(j%4)*270;y=(j//4)*295;sheet.paste(native(loadout,view,f).resize((270,270),Image.Resampling.LANCZOS),(x,y+25));d.text((x+8,y+7),f'{loadout}/{view} f{f}',fill='#262522')
   p=H/f'inspect_{loadout}_{view}_{offset//24+1}.jpg';sheet.save(p,quality=93);sheets.append(str(p))
 return sheets
if len(sys.argv)>1 and sys.argv[1].startswith('--inspect='):
 loadout=sys.argv[1].split('=',1)[1];assert loadout in ['saber','lance']
 S=json.loads((H/(loadout+'_scene_receipt.json')).read_text());A=json.loads((H/(loadout+'_render_receipt.json')).read_text());assert sha(S['scene'])==S['scene_sha256']==A['scene_sha256']
 print('Actual completed native inspection bank:',len(make_sheets(loadout)));sys.exit(0)
boxes={};edge=[]
for view in views:
 bb=[]
 for loadout in ['saber','lance']:
  S=json.loads((H/(loadout+'_scene_receipt.json')).read_text());A=json.loads((H/(loadout+'_render_receipt.json')).read_text());assert S['scene_sha256']==A['scene_sha256'] and sha(S['scene'])==S['scene_sha256']
  for f in frames:
   p=O/loadout/'review'/view/f'p{f:03d}.png';im=Image.open(p).convert('RGBA');al=np.array(im.getchannel('A'));n=int((al[[0,-1],:]>16).sum()+(al[:,[0,-1]]>16).sum());edge.append({'loadout':loadout,'view':view,'frame':f,'edge_pixels':n});b=im.getchannel('A').getbbox();assert b;bb.append(b)
 boxes[view]=(max(0,min(b[0] for b in bb)-16),max(0,min(b[1] for b in bb)-16),min(540,max(b[2] for b in bb)+16),min(540,max(b[3] for b in bb)+16))
(H/'framing_checks.json').write_text(json.dumps({'checks':edge,'failed_samples':[r for r in edge if r['edge_pixels']],'alpha_threshold':16,'scope':'Actual PNG framing, not continuous geometry certification'},indent=2));assert not any(r['edge_pixels'] for r in edge),'Render clipped; revise camera and rerender'
preview_scale=min(360/max(b[2]-b[0] for b in boxes.values()),345/max(b[3]-b[1] for b in boxes.values()))
for loadout in ['saber','lance']:
 gif=[];hashes={};sheets=[]
 for f in frames:
  row=Image.new('RGB',(1080,380),'#f0ece4');d=ImageDraw.Draw(row)
  for j,view in enumerate(views):
   im=native(loadout,view,f).crop(boxes[view]);im=im.resize((round(im.width*preview_scale),round(im.height*preview_scale)),Image.Resampling.LANCZOS);row.paste(im,(j*360+(360-im.width)//2,30+(345-im.height)//2));d.text((j*360+12,8),f'{loadout} | {view} | {(f-1)/40:.2f}s',fill='#262522')
   p=O/loadout/'review'/view/f'p{f:03d}.png';hashes[str(p)]=sha(p)
  gif.append(row.quantize(colors=128,method=Image.Quantize.MEDIANCUT,dither=Image.Dither.NONE))
 out=H/f'mameluke_relaxed_{loadout}_r74.gif';gif[0].save(out,save_all=True,append_images=gif[1:],duration=50,loop=0,optimize=True)
 check=Image.open(out);duration=0
 for i in range(check.n_frames):check.seek(i);duration+=check.info['duration']
 assert duration==3600
 assert out.stat().st_size<5_000_000,('Review GIF exceeds5MB',out.stat().st_size)
 sheets=make_sheets(loadout)
 Image.open(out).convert('RGB').save(H/f'inspect_encoded_{loadout}_start.png')
 for i in [36,71]:check.seek(i);check.convert('RGB').save(H/f'inspect_encoded_{loadout}_{i:02d}.png')
 (H/(loadout+'_media_receipt.json')).write_text(json.dumps({'gif':str(out),'gif_sha256':sha(out),'scene_sha256':json.loads((H/(loadout+'_scene_receipt.json')).read_text())['scene_sha256'],'native_frames_per_view':72,'encoded_frames':check.n_frames,'total_duration_ms':duration,'native_png_sha256':hashes,'inspection_sheets':sheets,'fixed_crop_union_both_loadouts':boxes,'shared_preview_resize_scale_all_views_loadouts':preview_scale,'appearance':'Native materials; fixed crop/composite/resize/labels/GIF quantization only. No generated or painted animation.','author_review':'pending','installed':False},indent=2))
 print('Complete native idle review assembled:',loadout,duration,'ms')
