from pathlib import Path
import sys,json
import numpy as np
from PIL import Image
import media
H=Path(__file__).parent;argument=sys.argv[1];style=argument.split(':')[0];anatomy=argument.endswith(':anatomy') or argument.endswith(':rebuild');repair=argument.endswith(':corrected') or anatomy;suffix='_layer_anatomy' if anatomy else '_layer_corrected' if repair else '_layer';data=json.loads((H/(style+suffix+'_render.json')).read_text());root=Path('C:/CodexArtReviews/shcde-mameluke-r116');out=root/('layers_anatomy' if anatomy else 'layers_corrected' if repair else 'layers')/style;reports=[];deliver=[]
for weapon in ['saber','lance']:
 sheet=[]
 for facing in range(8):
  selected={r['mode']:r for r in data['images'] if r['weapon']==weapon and r['facing']==facing};assert len(selected)==4
  ims={k:Image.open(v['path']).convert('RGBA') for k,v in selected.items()};semantic=np.asarray(ims['semantic_lower']);leak=int(((semantic[:,:,0]>180)&(semantic[:,:,2]<80)&(semantic[:,:,3]>10)).sum());assert leak==0,('Upper geometry leaked into semantic lower pass',weapon,facing,leak);dark=int(((semantic[:,:,2]<20)&(semantic[:,:,3]>240)).sum())
  if repair:assert dark==0,('Opaque dark artifacts in lower semantic pass',weapon,facing,dark)
  composite=Image.alpha_composite(ims['lower'],ims['upper']);p=out/f'{weapon}_composite_{facing}.webp';composite.save(p,lossless=True,exact=True,method=4);native=np.asarray(ims['full']).astype(float)/255;actual=np.asarray(composite).astype(float)/255;delta=abs(native[:,:,:3]*native[:,:,3:4]-actual[:,:,:3]*actual[:,:,3:4]);foreground=(native[:,:,3]>.01)|(actual[:,:,3]>.01);error=float(delta[foreground].mean()) if foreground.any() else 0;reports.append({'weapon':weapon,'facing':facing,'semantic_upper_pixel_leaks':leak,'semantic_opaque_dark_pixels':dark,'premultiplied_foreground_RGB_mean_error':error,'pixels_delta_over_20_255':int((delta.max(2)>20/255).sum()),'numeric_pass':error<.03 and (not repair or dark==0)})
  for mode in ['full','lower','upper']:
   d=media.still(selected[mode]['path'],out/f'{weapon}_{mode}_{facing}.webp');deliver.append(d);sheet.append({'path':d['path'],'label':f'{facing*45} {mode}'})
  deliver.append({'path':str(p),'sha256':media.sha(p)});sheet.append({'path':str(p),'label':f'{facing*45} composite'})
  if repair:deliver.append(media.still(selected['semantic_lower']['path'],out/f'{weapon}_semantic_lower_{facing}.webp'))
  for im in ims.values():im.close()
 deliver.append(media.sheet(sheet,out/(weapon+'_layer_comparison.webp'),4,210))
(H/(style+suffix+'_delivery.json')).write_text(json.dumps({'source':data,'deliverables':deliver,'pixel_checks':reports,'all_numeric_pass':all(r['numeric_pass'] for r in reports),'anatomical_layer_labels':anatomy,'visual_review':'pending'},indent=2)+'\n');media.cleanup([r for r in data['images'] if Path(r['path']).suffix=='.png'],root,H/(style+suffix+'_cleanup.json'));print('Layer proofs packed; numeric pass:',all(r['numeric_pass'] for r in reports))
