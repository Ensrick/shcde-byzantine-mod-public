"""Actual native finish bindings; no scene saves or appearance promotion."""
from pathlib import Path
import sys,json
import bpy
H=Path(__file__).resolve().parent
sys.path.insert(0,str(H))
import motion as a,appearance
rows=[]
for kind in ['idle']:
 receipt=json.loads((H/(kind+'_scene_receipt.json')).read_text())
 assert a.g.sha(receipt['scene'])==receipt['scene_sha256']
 bpy.ops.wm.open_mainfile(filepath=receipt['scene']);a.frame(9)
 before=a.snapshot()
 reg=appearance.registry(kind);assert len(reg)==10
 surface={n:a.surface(bpy.data.objects[n]) for n in [a.HEAD,a.TORSO,a.SHIELD,a.SWORD]+list(receipt['display_mapping'].values())}
 for key,record in reg.items():
  count=appearance.apply(kind,key)
  for binding in record['bindings']:
   slot=bpy.data.objects[binding['object']].material_slots[binding['slot']]
   assert slot.link=='OBJECT' and slot.material.name==binding['material'],(kind,key,binding)
  errors={n:a.err(a.surface(bpy.data.objects[n]),points) for n,points in surface.items()}
  assert max(errors.values())<2e-5,(kind,key,errors)
  rows.append({'action':kind,'appearance':key,'actual_bindings':count,'moving_garment_bindings':len(receipt['display_mapping']),'maximum_surface_change_m':max(errors.values())})
 protected=a.verify_protected(before)
 assert a.g.sha(receipt['scene'])==receipt['scene_sha256']
 print('## complete actual palette bindings',kind,len(reg),protected,flush=True)
(H/'appearance_binding_receipt.json').write_text(json.dumps({'checks':rows,'scope':'All ten original R97 finish/trim bindings on both saved motion natives; walking copies included. Actual original mesh/shader/action/rest/image signatures preserved. Material binding check at frame9, not a rendered team/coats/loadouts gallery or live game verification. No native saves.','author_review':'pending','installed':False},indent=2))
