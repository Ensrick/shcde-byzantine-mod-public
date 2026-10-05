"""Freeze the accepted jacket trim and rebind it; no motion or material edits."""
import bpy,json,sys,hashlib
import numpy as np
from pathlib import Path
from mathutils import Vector
from mathutils.bvhtree import BVHTree
HERE=Path(__file__).resolve().parent;ART=HERE.parents[2]
sys.path[:0]=[str(ART/'tools'),str(ART/'lord/animation_review')]
import gear_kit as gk,anim_cookbook as ac,guard_attachment_bindings as bindings
ROOT=Path('D:/CodexArtBackups/lord-attack-r18/flicker_r19');ROOT.mkdir(exist_ok=True)
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
source=Path(bpy.data.filepath);SOURCE='c1246ec1b2f87ac178fde8daa45b2542b50817d8c79c32cab2fbdedecc9538b0';assert sha(source)==SOURCE
rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];scene=bpy.context.scene;body=bpy.data.objects['Male_Peasant_Body']
assert rig.animation_data.action.name=='Lord_R18_Complete_Overhead_Mace_Attack_and_Recovery'
def actions():
 return {a.name:hashlib.sha256(json.dumps([(f.data_path,f.array_index,[(list(k.co),k.interpolation) for k in f.keyframe_points]) for f in ac.channelbag(a).fcurves]).encode()).hexdigest() for a in bpy.data.actions}
def protected():
 return dict(actions=actions(),rig_rest=[(b.name,[list(r) for r in b.matrix_local]) for b in rig.data.bones],
             mesh_raw={o.name:hashlib.sha256(json.dumps(dict(co=[list(v.co) for v in o.data.vertices],faces=[(list(p.vertices),p.material_index) for p in o.data.polygons],weights=[[(g.group,g.weight) for g in v.groups] for v in o.data.vertices],uv=[(u.name,[list(d.uv) for d in u.data]) for u in o.data.uv_layers])).encode()).hexdigest() for o in bpy.data.objects if o.type=='MESH' and o!=body})
before=protected();orig=body.data;orig.use_fake_user=True
scene.frame_set(0);bpy.context.view_layer.update();before0,_=gk.world_mesh(body)
arm=next(m for m in body.modifiers if m.type=='ARMATURE');assert not arm.use_deform_preserve_volume
assert arm.use_vertex_groups and not arm.use_bone_envelopes
source_arm=dict(use_multi_modifier=arm.use_multi_modifier,vertex_group=arm.vertex_group,invert_vertex_group=arm.invert_vertex_group)
assert not source_arm['use_multi_modifier'] and not source_arm['vertex_group']
dg=bpy.context.evaluated_depsgraph_get();mesh=bpy.data.meshes.new_from_object(body.evaluated_get(dg),preserve_all_data_layers=True,depsgraph=dg);mesh.name='Lord_R19_Stable_Trimmed_Jacket_and_Protected_Body'
group_names={g.index:g.name for g in body.vertex_groups}
# Boolean-generated boundary vertices can lose deform weights. Transfer those
# only from actual pre-cut source garment triangles in this reference pose.
cut=body.modifiers['Lord R41 hide coat beneath chest armor'];cut.show_viewport=False
bpy.context.view_layer.update();dg=bpy.context.evaluated_depsgraph_get()
uncut=bpy.data.meshes.new_from_object(body.evaluated_get(dg),preserve_all_data_layers=True,depsgraph=dg)
cut.show_viewport=True;bpy.context.view_layer.update();uncut.calc_loop_triangles()
source_points=[body.matrix_world@v.co for v in uncut.vertices]
source_triangles=[t.vertices[:] for t in uncut.loop_triangles if uncut.polygons[t.polygon_index].material_index==1]
tree=BVHTree.FromPolygons(source_points,source_triangles,all_triangles=True)
transferred=[];pending_weights={}
def barycentric(P,A,B,C):
 v0=B-A;v1=C-A;v2=P-A;d00=v0.dot(v0);d01=v0.dot(v1);d11=v1.dot(v1);d20=v2.dot(v0);d21=v2.dot(v1)
 denom=d00*d11-d01*d01;assert abs(denom)>1e-15
 b=(d11*d20-d01*d21)/denom;c=(d00*d21-d01*d20)/denom
 w=np.maximum(np.array([1-b-c,b,c]),0);return w/w.sum()
M={p.name:np.array(rig.matrix_world@p.matrix@p.bone.matrix_local.inverted()@rig.matrix_world.inverted()@body.matrix_world) for p in rig.pose.bones}
bind_errors=[]
for v in mesh.vertices:
 weights=[(group_names[g.group],float(g.weight)) for g in v.groups if group_names[g.group] in M and g.weight>0]
 total=sum(w for n,w in weights)
 if total<1e-8:
  world=body.matrix_world@v.co;point,normal,index,distance=tree.find_nearest(world);assert index is not None and distance<.002,(v.index,distance)
  ids=source_triangles[index];bc=barycentric(point,*[source_points[i] for i in ids]);bygroup={}
  for i,alpha in zip(ids,bc):
   for g in uncut.vertices[i].groups:
    if group_names[g.group] in M:bygroup[g.group]=bygroup.get(g.group,0)+float(g.weight)*float(alpha)
  weights=[(group_names[i],w) for i,w in bygroup.items() if w>1e-8];total=sum(w for n,w in weights)
  pending_weights[v.index]={i:w/total for i,w in bygroup.items() if w>1e-8};transferred.append(dict(vertex=v.index,source_distance_m=distance))
 assert abs(total-1)<2e-5,(v.index,total)
 matrix=sum((M[n]*(w/total) for n,w in weights),np.zeros((4,4)))
 world=body.matrix_world@v.co;raw=bindings.inverse_height(world)
 q=np.linalg.solve(matrix,np.r_[raw,1]);v.co=q[:3]
 recovered=bindings.forward_height(Vector((matrix@q)[:3]));bind_errors.append((recovered-world).length)
assert max(bind_errors)<2e-6
modifiers=[dict(name=m.name,type=m.type,node_group=m.node_group.name if m.type=='NODES' else None) for m in body.modifiers]
for m in list(body.modifiers):body.modifiers.remove(m)
body.data=mesh
for index,weights in pending_weights.items():
 for group,weight in weights.items():body.vertex_groups[group].add([index],weight,'REPLACE')
bpy.data.meshes.remove(uncut)
body.modifiers.new('R19 stable jacket native skin','ARMATURE').object=rig
bindings.add_height(body)
body['lord_r19_source_body_mesh']=orig.name;body['lord_r19_trim_reference_frame']=0
bpy.context.view_layer.update();after0,_=gk.world_mesh(body);assert len(before0)==len(after0)
start_error=float(np.max(np.abs(before0-after0)));assert start_error<2e-5,start_error
assert before==protected(),'Unrelated geometry or action changed'
topology=[]
for f in range(109):
 scene.frame_set(f);bpy.context.view_layer.update();ev=body.evaluated_get(bpy.context.evaluated_depsgraph_get());me=ev.to_mesh()
 topology.append(dict(frame=f,vertices=len(me.vertices),faces=len(me.polygons),coat_faces=sum(p.material_index==1 for p in me.polygons),nongold_faces=sum(p.material_index!=1 for p in me.polygons)))
 assert all(np.isfinite(v.co).all() for v in me.vertices)
 ev.to_mesh_clear()
assert len({(r['vertices'],r['faces'],r['coat_faces'],r['nongold_faces']) for r in topology})==1
scene.frame_set(0);bpy.context.preferences.filepaths.save_version=0
out=ROOT/'Lord_R19_Stable_Jacket_Attack_REVIEW.blend';bpy.ops.wm.save_as_mainfile(filepath=str(out),compress=True)
assert sha(source)==SOURCE
report=dict(source=source.as_posix(),source_sha256=SOURCE,candidate=out.as_posix(),candidate_sha256=sha(out),action=rig.animation_data.action.name,
            reason='Live R41 Boolean discarded coat geometry in several attack poses; evaluated frame-0 trim frozen and inverse-bound to original native skin.',
            changed_object=body.name,original_raw_mesh_retained=orig.name,original_modifier_stack=modifiers,reference_frame=0,
            reference_evaluated_max_coordinate_error_m=start_error,inverse_bind_max_error_m=max(bind_errors),
            generated_boundary_weight_transfers=transferred,
            original_actions_unchanged=len(before['actions']),unrelated_mesh_raw_unchanged=len(before['mesh_raw']),
            rest_bones_unchanged=len(before['rig_rest']),full_integer_topology_samples=topology,
            author_review='pending',known_limitations=['Covered rear-waist contacts and rigid cape transport from R18 remain.','Frozen coat trim requires full-action fitting/visual review; stable topology alone does not certify garment clearance.'])
(ROOT/'jacket_fix.json').write_text(json.dumps(report,indent=2));print('## stable jacket saved',json.dumps({k:v for k,v in report.items() if k!='full_integer_topology_samples'}),flush=True)
