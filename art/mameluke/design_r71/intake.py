"""Freeze the approved ordinary death; inventory the existing horse arrow."""
from pathlib import Path
import json,hashlib,sys
H=Path(__file__).resolve().parent
R=Path('C:/Users/danjo/source/repos/shcde-byzantine-mod')
O=Path('C:/Users/danjo/AppData/Local/CodexArt/shcde-mameluke-design/design_r71')
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
if __name__=='__main__':
 import bpy
 S=json.loads((H.parent/'design_r70/scene_receipt.json').read_text())
 assert sha(S['scene'])==S['sha256']
 donor=R/'art/border_rider/review/arrow_size_spear_settle_r56/_work/Border_Rider_Arrow_Death_Settled_Spear_R56_DRAFT.blend'
 assert sha(donor)=='60427f7da571d6e2d586ec862003280301719cbed582bb3a3a64e8ffbcf6a99b'
 O.mkdir(parents=True,exist_ok=True)
 bpy.ops.wm.open_mainfile(filepath=S['scene'])
 s=bpy.context.scene;s.frame_set(1);bpy.context.view_layer.update()
 inventory=[]
 for o in s.objects:
  if o.type in ['MESH','CURVE'] and not o.hide_render:
   inventory.append({'name':o.name,'type':o.type,'dimensions':list(o.dimensions),'location':list(o.matrix_world.translation),'modifiers':[[m.name,m.type,m.show_viewport,m.show_render] for m in o.modifiers]})
 with bpy.data.libraries.load(str(donor),link=False) as (a,b):
  b.objects=['BR_R55_Arrow_Horse_Front_Flank']
 arrow=b.objects[0];assert arrow is not None
 vertices=[list(v.co) for v in arrow.data.vertices]
 rec={'source':S['scene'],'source_sha256':S['sha256'],'source_private_commit':'bcd9bb20',
  'source_approval':{'date':'2026-10-09','author_quote':'Excellent! Next arrow!','scope':'Shown R70 saber/Seljuk-shield native three-view death; not export or game acceptance'},
  'arrow_donor':str(donor),'arrow_donor_sha256':sha(donor),'arrow_object':arrow.name,
  'arrow_geometry_source_scene_sha256':sha(donor),'arrow_local_min':[min(v[i] for v in vertices) for i in range(3)],'arrow_local_max':[max(v[i] for v in vertices) for i in range(3)],
  'inventory':inventory,'frames':[1,233],'fps':40,'hold_from':193,
  'allowed_changes':'One embedded arrow following actual horse-front barding surface. All existing body, props, physics, cloth, blood, materials and timing unchanged.',
  'output':str(O),'status':'PROPOSED native arrow death; no export/install'}
 (H/'intake.json').write_text(json.dumps(rec,indent=2),encoding='utf-8')
 print('## frozen R70 ordinary death; inventoried',len(inventory),'visible parts; arrow range',rec['arrow_local_min'],rec['arrow_local_max'],flush=True)
