"""Queue20 native presets covering all armor/trim options and every selector axis."""
from pathlib import Path
import json,urllib.request,time
H=Path(__file__).parent;rows=[];index=0
for style in ['scale','lamellar']:
 receipt=H.parent/'design_r116'/(style+'_layer_anatomy_delivery.json')
 while not receipt.exists():time.sleep(20)
 evidence=json.loads(receipt.read_text());assert evidence['all_numeric_pass'] and evidence['anatomical_layer_labels'] and all(r['semantic_opaque_dark_pixels']==0 for r in evidence['pixel_checks']),'Corrected lower layer still needs review'
for style in ['scale','lamellar']:
 for finish in ['warm','blue_grey','ruddy','brass','charcoal']:
  for trim in ['gold','silver']:
   selection=dict(style=style,finish=finish,trim=trim,weapon=['saber','lance'][index%2],team=['red','blue','orange','yellow','purple','black','light_blue','green'][index%8],coat=['white','chestnut','dark_brown','black','grey'][index%5]);request=urllib.request.Request('http://127.0.0.1:8780/api/render',data=json.dumps(selection).encode(),headers={'Content-Type':'application/json'},method='POST')
   with urllib.request.urlopen(request) as result:rows.append(json.load(result))
   if index==0:
    # Prove the current recipe with the first real native set before queuing19
    # more. Fail closed rather than repeatedly spending resources on one fault.
    status=rows[-1]
    while status['status'] in ['queued','rendering']:
     time.sleep(3)
     with urllib.request.urlopen('http://127.0.0.1:8780/api/status/'+status['key']) as result:status=json.load(result)
    assert status['status']=='complete',status
   index+=1
(H/'coverage_jobs.json').write_text(json.dumps({'jobs':rows,'scope':'Twenty presets cover every armor/trim pair and all other axes. The full Cartesian product is available on demand, not pre-rendered.'},indent=2)+'\n');print('Queued20 native eight-facing presets')
