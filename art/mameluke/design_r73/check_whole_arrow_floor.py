"""Check the whole rigid arrow, including shaft faces spanning the entry."""
from pathlib import Path
import sys,json
import bpy,numpy as np
H=Path(__file__).resolve().parent
sys.path[:0]=[str(H),str(H.parent/'design_r67')]
from build import sha,frame
import bulk_surface
S=json.loads((H/'scene_receipt.json').read_text());assert sha(S['scene'])==S['sha256']
bpy.ops.wm.open_mainfile(filepath=S['scene']);arrow=bpy.data.objects[S['arrow']]
assert arrow.parent is None and not arrow.constraints and not arrow.modifiers and not arrow.data.shape_keys
assert not arrow.animation_data.drivers and not arrow.data.animation_data
coords=np.asarray([v.co for v in arrow.data.vertices],dtype=np.float64)
used=np.unique([i for p in arrow.data.polygons for i in p.vertices]);assert len(used)>20
samples=[1,14,15,32.5,40.5,73,193,233];baseline={}
for f in samples:frame(f);baseline[f]=bulk_surface.surface(arrow)[0]
states=[(m,m.show_viewport) for o in bpy.context.scene.objects if o.type=='MESH' for m in o.modifiers]
for m,state in states:m.show_viewport=False
proof=[]
for f in samples:
 frame(f);actual=bulk_surface.surface(arrow)[0];m=np.asarray(arrow.evaluated_get(bpy.context.evaluated_depsgraph_get()).matrix_world)
 value=coords@m[:3,:3].T+m[:3,3]
 error=float(np.max(np.abs(value-actual)));unchanged=float(np.max(np.abs(actual-baseline[f])))
 assert error<3e-6 and unchanged<3e-6
 proof.append({'frame':f,'native_rigid_world_error_m':error,'unrelated_modifier_disabled_error_m':unchanged})
rows=[]
for k in range(929):
 f=1+k/4;frame(f);m=np.asarray(arrow.evaluated_get(bpy.context.evaluated_depsgraph_get()).matrix_world)
 v=coords@m[:3,:3].T+m[:3,3];minimum=float(v[used,2].min());assert minimum>=-.002,(f,minimum)
 rows.append({'frame':f,'minimum_whole_arrow_rendered_vertex_z_m':minimum})
for m,state in states:m.show_viewport=state
(H/'whole_arrow_floor_checks.json').write_text(json.dumps({'scene_sha256':S['sha256'],'samples':len(rows),'native_cache_proof':proof,
 'minimum_whole_arrow_z_m':min(x['minimum_whole_arrow_rendered_vertex_z_m'] for x in rows),'checks':rows,'failures':[],
 'scope':'Actual whole rigid arrow including embedded head and every shaft endpoint at929 quarter phases. No modifier/parent/constraint/driver dependencies; eight native geometry checks establish rigid extraction and independence from unrelated body modifiers. Nothing saved.',
 'clarification':'saved_checks.minimum_exposed_arrow_z_m reports only original vertices outward of25mm; long shaft faces span entry. This separate stronger whole-arrow floor check includes all rendered endpoints, bounding all rigid triangles.'},indent=2))
assert sha(S['scene'])==S['sha256']
print('## entire rigid arrow floor clear',len(rows),'minimum',min(x['minimum_whole_arrow_rendered_vertex_z_m'] for x in rows),flush=True)
