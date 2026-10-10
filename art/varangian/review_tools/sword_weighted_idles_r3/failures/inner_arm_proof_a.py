"""Extract actual evaluated left-arm surfaces for a labelled diagnostic only."""
import bpy,json,math,hashlib,importlib.util
import numpy as np
from pathlib import Path
from mathutils import Vector
R=Path(__file__).resolve().parents[4];H=Path(__file__).resolve().parent;O=R/'art/varangian/review/sword_weighted_idles_r3';S=R/'art/varangian/review/sword_adjustment_idles_r2/shield/candidate.blend'
bpy.ops.wm.open_mainfile(filepath=str(S),load_ui=False);sc=bpy.context.scene;sc.frame_set(0);bpy.data.objects['Shared_Humanoid_Height'].rotation_euler.z=0;bpy.context.view_layer.update();rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];shield=bpy.data.objects['Varangian_Core_sword_shield_Shield'];dg=bpy.context.evaluated_depsgraph_get();records=[];diagnostics=[]
for o in list(bpy.data.objects):
 if o.type!='MESH' or o.hide_render or not o.vertex_groups:continue
 names={g.index:g.name for g in o.vertex_groups};selected={i for i,n in names.items() if n.endswith('_l') and n.startswith(('upperarm','lowerarm','hand','thumb','index','middle','ring','pinky'))}
 if not selected:continue
 e=o.evaluated_get(dg);m=e.to_mesh();m.calc_loop_triangles();weights=[sum(g.weight for g in v.groups if g.group in selected) for v in m.vertices];tris=[t for t in m.loop_triangles if min(weights[i] for i in t.vertices)>.45]
 if not tris:e.to_mesh_clear();continue
 ids=sorted({i for t in tris for i in t.vertices});remap={v:i for i,v in enumerate(ids)};mesh=bpy.data.meshes.new('Diagnostic actual left arm | '+o.name);mesh.from_pydata([e.matrix_world@m.vertices[i].co for i in ids],[],[tuple(remap[i] for i in t.vertices) for t in tris]);mesh.update()
 for mat in m.materials:mesh.materials.append(mat)
 for p,t in zip(mesh.polygons,tris):p.material_index=t.material_index;p.use_smooth=True
 for olduv in m.uv_layers:
  uv=mesh.uv_layers.new(name=olduv.name)
  for p,t in zip(mesh.polygons,tris):
   for j,oldloop in zip(p.loop_indices,t.loops):uv.data[j].uv=olduv.data[oldloop].uv
 obj=bpy.data.objects.new(mesh.name,mesh);sc.collection.objects.link(obj);diagnostics.append(obj);records.append({'source_object':o.name,'original_evaluated_vertices':len(m.vertices),'selected_vertices':len(ids),'triangles':len(tris),'weight_groups':[names[i] for i in selected],'bounds':[[min(mesh.vertices[j].co[i] for j in range(len(mesh.vertices))),max(mesh.vertices[j].co[i] for j in range(len(mesh.vertices)))] for i in range(3)]});e.to_mesh_clear()
assert any(x['selected_vertices']>0 for x in records)
keep=[shield]+list(shield.children_recursive)+diagnostics
hidden=[]
for o in bpy.data.objects:
 if o.type=='MESH' and not o.hide_render and o not in keep:hidden.append(o.name);o.hide_render=True
spec=importlib.util.spec_from_file_location('production',R/'art/varangian/composite_review/render.py');comp=importlib.util.module_from_spec(spec);spec.loader.exec_module(comp);comp.setup_camera(960,16);sc.cycles.device='CPU';comp.rs.set_view(sc,comp.CFG['render']['view_transform'],comp.CFG['render']['look']);sc.render.resolution_x=960;sc.render.resolution_y=900;sc.render.use_motion_blur=False
folder=O/'actual_inner_arm';folder.mkdir(exist_ok=False);focus=(rig.matrix_world@rig.pose.bones['lowerarm_l'].head+rig.matrix_world@rig.pose.bones['hand_l'].head)/2;camera=sc.camera;renders=[]
for name,direction in [('inner_rear',Vector((-.8,1,.32))),('inner_front',Vector((-.9,-.7,.28)))]:
 camera.location=focus+direction.normalized()*3;camera.rotation_euler=(focus-camera.location).to_track_quat('-Z','Y').to_euler();camera.data.ortho_scale=.9;bpy.context.view_layer.update();p=folder/(name+'.png');comp.shot(p);renders.append({'file':p.name,'sha256':hashlib.sha256(p.read_bytes()).hexdigest()})
local=np.array([tuple(v.co) for v in shield.data.vertices]);world=np.array([tuple(shield.matrix_world@v.co) for v in shield.data.vertices]);_,ev=np.linalg.eigh(np.cov(world.T));normal=ev[:,0];center=np.array(shield.matrix_world.translation);elbow=np.array(rig.matrix_world@rig.pose.bones['lowerarm_l'].head);wrist=np.array(rig.matrix_world@rig.pose.bones['hand_l'].head)
report={'source':str(S.relative_to(R)),'source_sha256':hashlib.sha256(S.read_bytes()).hexdigest(),'selection':records,'hidden':hidden,'renders':renders,'board_local_ranges':np.array([local.min(axis=0),local.max(axis=0)]).tolist(),'board_best_fit_normal':normal.tolist(),'elbow_signed_plane_distance_m':float((elbow-center)@normal),'wrist_signed_plane_distance_m':float((wrist-center)@normal),'diagnostic':'Clothing/torso/other arm hidden; actual evaluated left-arm sleeve/bracer/glove surfaces retained with original UVs/materials. Does not change or save candidate. PCA distances are to board centroid plane, not exact support clearance.','visible_hardware':'Current shield board and paint only; older hidden band/rivets remain hidden.'}
(H/'INNER_ARM_PROOF.json').write_text(json.dumps(report,indent=2),encoding='utf-8');print('ACTUAL_LEFT_ARM_PROOF_COMPLETE',flush=True)
