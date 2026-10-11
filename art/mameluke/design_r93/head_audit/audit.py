"""Read-only R92 rear-head visibility audit; no native scene is saved."""
from pathlib import Path
import bpy, json, sys, hashlib, numpy as np
H=Path(__file__).resolve().parent
P=H.parents[1]
sys.path[:0]=[str(P/'design_r88'),str(P/'design_r74')]
import guard as g, idle as old
receipt=json.loads((P/'design_r92/scene_receipt.json').read_text())
source=Path(receipt['scene']); assert g.sha(source)==receipt['scene_sha256']
OUT=Path('C:/Users/danjo/AppData/Local/CodexArt/shcde-mameluke-design/design_r93/head_audit');OUT.mkdir(parents=True,exist_ok=True)
assert not (H/'audit_receipt.json').exists()
bpy.ops.wm.open_mainfile(filepath=str(source));s=bpy.context.scene;s.frame_set(1);bpy.context.view_layer.update()
h=bpy.data.objects['CC0_Head_Only'];mods=[]
for m in h.modifiers:
 d={'name':m.name,'type':m.type,'show_viewport':m.show_viewport,'show_render':m.show_render}
 if m.type=='MASK':d.update(vertex_group=m.vertex_group,invert_vertex_group=m.invert_vertex_group,threshold=m.threshold)
 if m.type=='ARMATURE':d['object']=m.object.name if m.object else None
 mods.append(d)
mask=h.modifiers.get('Hide_scalp_covered_by_helmet_R26');assert mask and mask.type=='MASK' and mask.show_render and mask.show_viewport
keep=h.vertex_groups[mask.vertex_group]
hidden=[v.index for v in h.data.vertices if not any(q.group==keep.index and q.weight>mask.threshold for q in v.groups)]
assert len(hidden)==158
geo=g.geo(h)
attr=h.data.attributes.new('_R93_READ_ONLY_ID','INT','POINT')
for i,row in enumerate(attr.data):row.value=i
def current():
 bpy.context.view_layer.update();ev=h.evaluated_get(bpy.context.evaluated_depsgraph_get());me=ev.to_mesh(preserve_all_data_layers=True,depsgraph=bpy.context.evaluated_depsgraph_get())
 try:
  ids=np.array([x.value for x in me.attributes['_R93_READ_ONLY_ID'].data],np.int32)
  co=np.array([ev.matrix_world@v.co for v in me.vertices]);used=sorted({i for p in me.polygons for i in p.vertices})
  counts={}
  for p in me.polygons:
   for a,b in zip(p.vertices, list(p.vertices)[1:]+list(p.vertices)[:1]):
    e=tuple(sorted((int(a),int(b))));counts[e]=counts.get(e,0)+1
  edges=[e for e,c in counts.items() if c==1]
  adjacency={}
  for a,b in edges:adjacency.setdefault(a,set()).add(b);adjacency.setdefault(b,set()).add(a)
  parts=[];done=set()
  for a in adjacency:
   if a in done:continue
   seen={a};queue=[a]
   while queue:
    q=queue.pop()
    for n in adjacency[q]:
     if n not in seen:seen.add(n);queue.append(n)
   done|=seen;vv=co[sorted(seen)];parts.append({'vertices':len(seen),'original_ids':ids[sorted(seen)].tolist(),'world_bounds':[vv.min(0).tolist(),vv.max(0).tolist()]})
  return dict(vertices=len(me.vertices),polygons=len(me.polygons),face_bearing_vertices=len(used),used_original_ids=ids[used].tolist(),face_world_bounds=[co[used].min(0).tolist(),co[used].max(0).tolist()],boundary_edges=len(edges),boundary_components=sorted(parts,key=lambda q:-q['vertices']),used_original_world={str(ids[i]):co[i].tolist() for i in used})
 finally:ev.to_mesh_clear()
masked=current();mask.show_viewport=mask.show_render=False;full=current()
restored=sorted(set(full['used_original_ids'])-set(masked['used_original_ids']))
assert len(restored)==158
restored_co=np.array([full['used_original_world'][str(i)] for i in restored])
mask.show_viewport=mask.show_render=True;h.data.attributes.remove(attr);assert g.geo(h)==geo
cfg=json.loads((old.R/'art/hoplite/sprites/sprite_config.json').read_text());old.rs.setup_render(cfg,8);old.rs.setup_lights(cfg,'hoplite-b');s.render.threads=1;s.cycles.device='CPU'
cam=old.gk.ensure_camera('R93 rear head mask audit');rows=[]
for enabled,tag in [(True,'masked'),(False,'restored_scalp')]:
 mask.show_viewport=mask.show_render=enabled;bpy.context.view_layer.update()
 for view,direction in [('back',(0,-1,-.06)),('right',(1,0,-.06))]:
  old.gk.aim_camera(cam,(0,-.315,2.21),direction,.54);q=OUT/(tag+'_'+view+'.png');assert not q.exists();old.gk.render_png(cam,q,(480,480));rows.append(dict(state=tag,view=view,path=str(q),sha256=g.sha(q)))
  print('## R93 head audit rendered',tag,view,flush=True)
# Actual topology inspection without helmet/beard; Cycles keeps native skin.
for o in s.objects:
 if o.type in ['MESH','CURVE']:o.hide_render=o.name!='CC0_Head_Only'
for enabled,tag in [(True,'naked_masked'),(False,'naked_restored_scalp')]:
 mask.show_viewport=mask.show_render=enabled;bpy.context.view_layer.update()
 old.gk.aim_camera(cam,(0,-.315,2.19),(0,-1,-.05),.46);q=OUT/(tag+'.png');assert not q.exists();old.gk.render_png(cam,q,(480,480));rows.append(dict(state=tag,view='back',path=str(q),sha256=g.sha(q)))
 print('## R93 naked head audit rendered',tag,flush=True)
assert g.sha(source)==receipt['scene_sha256']
result=dict(source_scene=str(source),source_sha256=receipt['scene_sha256'],head_object=h.name,modifiers=mods,hidden_original_ids=hidden,restored_original_face_bearing_vertices=len(restored),restored_world_bounds=[restored_co.min(0).tolist(),restored_co.max(0).tolist()],masked=masked,unmasked=full,renders=rows,coverage='Original R92 saved static frame1. Modifier-only in-memory audition and native Cycles8/hoplite-b views. No scene save or integrated correction. Restoring scalp is not a head/neck pose correction.',installed=False)
(H/'audit_receipt.json').write_text(json.dumps(result,indent=2));print('## R93 head mask audit complete',len(restored),len(masked['boundary_components']),len(full['boundary_components']),flush=True)
