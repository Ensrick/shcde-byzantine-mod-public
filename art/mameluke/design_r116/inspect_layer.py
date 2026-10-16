"""Inspect evaluated material/face semantics, camera and holdout flags; no media."""
from pathlib import Path
import sys,json
import bpy,numpy as np
H=Path(__file__).parent;sys.path.insert(0,str(H));import layer_setup as layer
f=layer.motion;c=f.c;n=json.loads((H/'scale_audit.json').read_text());x,base=c.load('scale','riding',n['scene']);up,br,offset,support=f.r.action(x,base,6);phases=list(up['indices']);f.apply(x,up,base,br,support,phases.index(55),phases.index(9),offset,'saber');parts=layer.partition(x);bindings=layer.materials('lower');rows=[]
for ob in bpy.context.scene.objects:
 if ob.type not in ['MESH','CURVE'] or ob.hide_render:continue
 e=ob.evaluated_get(bpy.context.evaluated_depsgraph_get());m=e.to_mesh()
 try:
  attr=m.attributes.get(layer.ATTRIBUTE);values=[v.value for v in attr.data] if attr else None;co=np.array([e.matrix_world@v.co for v in m.vertices]);used={p.material_index for p in m.polygons};retained=[p for p in m.polygons if values is None or values[p.index]<=.5];ids={i for p in retained for i in p.vertices};q=co[sorted(ids)] if ids else np.empty((0,3));weights=[]
  if ob.type=='MESH' and ob.visible_camera and len(q) and q[:,2].max()>1.85 and len(m.vertices)==len(ob.data.vertices):
   groups={g.index:g.name for g in ob.vertex_groups};upper={'spine_01'}|{b.name for b in x['rig'].pose.bones['spine_01'].children_recursive}
   for i in sorted(ids,key=lambda i:co[i,2],reverse=True)[:20]:
    weights.append({'vertex':i,'world':co[i].tolist(),'groups':[{'bone':groups[g.group],'weight':g.weight,'in_upper':groups[g.group] in upper,'deform':bool(x['rig'].data.bones[groups[g.group]].use_deform) if groups[g.group] in x['rig'].data.bones else None} for g in ob.data.vertices[i].groups]})
  rows.append({'object':ob.name,'camera':ob.visible_camera,'holdout':ob.is_holdout,'shadow_catcher':ob.is_shadow_catcher,'faces':len(m.polygons),'retained_lower_faces':len(retained),'attribute_bounds':[min(values),max(values)] if values else None,'retained_bounds':[q.min(0).tolist(),q.max(0).tolist()] if len(q) else None,'actual_materials':[(i,m.materials[i].name if m.materials[i] else None) for i in used],'object_materials':[(s.link,s.material.name if s.material else None) for s in ob.material_slots],'modifiers':[(v.name,v.type) for v in ob.modifiers],'top_lower_vertex_weights':weights})
 finally:e.to_mesh_clear()
anchors={name:{'rest_rig':list(x['rig'].data.bones[name].head_local),'posed_world':list((x['rig'].matrix_world@x['rig'].pose.bones[name].matrix).translation)} for name in ['pelvis','spine_01','spine_03','neck_01','Head']}
raw=[]
for ob in x['copies']:
 if ob.type!='MESH' or not any(m.type=='ARMATURE' and m.object==x['rig'] for m in ob.modifiers):continue
 world=x['rig'].matrix_world.inverted()@ob.matrix_world;q=np.array([world@v.co for v in ob.data.vertices]);raw.append({'object':ob.name,'rig_rest_bounds':[q.min(0).tolist(),q.max(0).tolist()]})
(H/'evaluated_lower_weights_diagnostic.json').write_text(json.dumps({'parts':parts,'bindings':bindings,'evaluated':rows,'anchors':anchors,'raw_bounds':raw},indent=2)+'\n');print('## evaluated layer diagnostics recorded',flush=True)
