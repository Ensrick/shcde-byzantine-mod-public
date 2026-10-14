"""Separate saved-file binding/visibility/modifier guard, beyond mesh hashes."""
from pathlib import Path
import sys,json
import bpy
H=Path(__file__).resolve().parent;sys.path.insert(0,str(H.parent/'design_r99'));import motion as a
S=json.loads((H/'scene_receipt.json').read_text(encoding='utf-8'))
def snapshot():
 answer={}
 for ob in bpy.context.scene.objects:
  if ob.type not in ['MESH','CURVE','ARMATURE']:continue
  answer[ob.name]={'type':ob.type,'parent':ob.parent.name if ob.parent else None,'parent_type':ob.parent_type,'parent_bone':ob.parent_bone,'parent_inverse':[list(r) for r in ob.matrix_parent_inverse],'hide_render':ob.hide_render,'hide_viewport':ob.hide_viewport,'materials':[(s.link,s.material.name if s.material else None) for s in ob.material_slots], 'modifiers':[(m.name,m.type,m.show_viewport,m.show_render,[(k,a.g.value(getattr(m,k))) for k in ['vertex_group','invert_vertex_group','use_deform_preserve_volume','use_vertex_groups'] if hasattr(m,k)],m.object.name if hasattr(m,'object') and m.object else None) for m in ob.modifiers]}
 return answer
source=S['appearance_source'];assert a.g.sha(source['scene'])==source['sha256'];bpy.ops.wm.open_mainfile(filepath=source['scene']);a.frame(1);before=snapshot()
counts={n:len(ob.evaluated_get(bpy.context.evaluated_depsgraph_get()).data.polygons) for n,ob in bpy.data.objects.items() if ob.type=='MESH' and n in before and not ob.hide_render}
assert a.g.sha(S['scene'])==S['scene_sha256'];bpy.ops.wm.open_mainfile(filepath=S['scene']);a.frame(1);after=snapshot();assert before==after,[(n,before[n],after.get(n)) for n in before if before[n]!=after.get(n)]
for phase in [1,69,145,193,289]:
 a.frame(phase)
 for n,count in counts.items():assert len(bpy.data.objects[n].evaluated_get(bpy.context.evaluated_depsgraph_get()).data.polygons)==count,('Visible topology changed',phase,n)
(H/'asset_guard_receipt.json').write_text(json.dumps({'source_sha256':source['sha256'],'candidate_sha256':S['scene_sha256'],'protected_object_bindings_visibility_modifiers_parents':len(before),'visible_mesh_counts':counts,'evaluated_count_phases':[1,69,145,193,289],'scope':'Saved-native object/binding/modifier/visibility preservation. Counts are topology diagnostics, not garment clearance.','passed':True},indent=2),encoding='utf-8');print('## saved production asset state protected',len(before),len(counts),flush=True)
