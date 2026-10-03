import bpy,sys,json,numpy as np
from pathlib import Path
R=Path(__file__).resolve().parents[4];OUT=R/'art/cataphract/review/shield_sentinel_round_r26'
sys.path[:0]=[str(R/'art/tools'),str(R/'art/cataphract/candidates/rear_trim_r7')]
import gear_kit as gk,common as c
rec=json.loads((R/'art/cataphract/shields/sentinel_round_sources.json').read_text());source=R/rec['entries'][0]['source_scene'];assert c.sha(source)==rec['entries'][0]['source_scene_sha256'];bpy.ops.wm.open_mainfile(filepath=str(source))
objects=[]
for o in bpy.context.scene.objects:
 if o.name.startswith('Sentinel_Alt_Round_R8_'):
  row={'name':o.name,'type':o.type,'parent':o.parent.name if o.parent else None,'matrix_basis':c.matrix(o.matrix_basis),'matrix_world':c.matrix(o.matrix_world),'hidden':o.hide_render,'mods':[(m.type,m.name) for m in o.modifiers]}
  if o.type=='MESH':
   co=np.array([v.co[:] for v in o.data.vertices]);world,tris=gk.world_mesh(o);row.update(local_bounds=[co.min(axis=0).tolist(),co.max(axis=0).tolist()],world_bounds=[world.min(axis=0).tolist(),world.max(axis=0).tolist()],materials=[(s.material.name,list(s.material.keys())) for s in o.material_slots],attributes=[(a.name,a.domain,a.data_type) for a in o.data.attributes]);row['material_coord_refs']=[(m.name,n.name,n.object.name if n.object else None) for m in o.data.materials if m.use_nodes for n in m.node_tree.nodes if n.type=='TEX_COORD']
  objects.append(row)
catrec=json.loads((R/'art/cataphract/review/shield_four_discs_r25/manifest.json').read_text());v=catrec['variants'][0];bpy.ops.wm.open_mainfile(filepath=str(R/v['scene']));carrier=bpy.data.objects['Cataphract_Shield']
OUT.mkdir(parents=True,exist_ok=True);(OUT/'probe.json').write_text(json.dumps({'sentinel_objects':objects,'cat_scene':v,'cat_carrier_basis':c.matrix(carrier.matrix_basis),'cat_carrier_world':c.matrix(carrier.matrix_world),'cat_carrier_parent':carrier.parent.name if carrier.parent else None},indent=2));print('## round-shield probe saved',flush=True)
