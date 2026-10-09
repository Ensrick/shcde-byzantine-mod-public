"""Actual original/mixed skinning correspondence and rigid-envelope coverage."""
import bpy,sys,json,numpy as np
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from common import *
from mathutils.bvhtree import BVHTree
r=json.loads((OUT/'manifest.json').read_text());assert sha(OUT/r['candidate'])==r['candidate_sha256']
bpy.ops.wm.open_mainfile(filepath=str(OUT/r['candidate']),load_ui=False)
sc=bpy.context.scene;rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];mail=bpy.data.objects['Varangian_Helmet_Mail'];cap=bpy.data.objects['Cloth collision only | rigid Head mail envelope'];mixed=bpy.data.objects['Cloth collision only | exact mixed mail'];groups={g.index:g.name for g in mail.vertex_groups}
rigid=sorted(v.index for v in mail.data.vertices if [(groups[g.group],g.weight) for g in v.groups if g.weight>1e-6]==[('Head',1.0)]);assert len(rigid)==142800
rigid_set=set(rigid);faces=[list(p.vertices) for p in mail.data.polygons if any(i not in rigid_set for i in p.vertices)];indices=sorted({i for p in faces for i in p});mapping={i:j for j,i in enumerate(indices)}
assert [list(p.vertices) for p in mixed.data.polygons]==[[mapping[i] for i in p] for p in faces]
assert all((mixed.data.vertices[j].co-mail.data.vertices[i].co).length<1e-8 for j,i in enumerate(indices))
for j,i in enumerate(indices):assert [(g.group,g.weight) for g in mixed.data.vertices[j].groups]==[(g.group,g.weight) for g in mail.data.vertices[i].groups]
assert all([(cap.vertex_groups[g.group].name,g.weight) for g in v.groups]==[('Head',1)] for v in cap.data.vertices)
tree=BVHTree.FromPolygons([v.co for v in cap.data.vertices],[list(p.vertices) for p in cap.data.polygons])
outside=max((mail.data.vertices[i].co-tree.find_nearest(mail.data.vertices[i].co)[0]).dot(tree.find_nearest(mail.data.vertices[i].co)[1]) for i in rigid)
assert outside<2e-6,('Rigid rest envelope does not cover source',outside)
def array(o):
 e=o.evaluated_get(bpy.context.evaluated_depsgraph_get());m=e.to_mesh();arr=np.empty(len(m.vertices)*3,dtype=np.float32);m.vertices.foreach_get('co',arr);e.to_mesh_clear();return arr.reshape(-1,3)
base=np.array([list(mail.data.vertices[i].co) for i in rigid]);maximum_mixed=0;maximum_rigid=0
for f in range(145):
 sc.frame_set(f);bpy.context.view_layer.update();all_mail=array(mail);subset=array(mixed)
 maximum_mixed=max(maximum_mixed,float(np.max(np.linalg.norm(all_mail[indices]-subset,axis=1))))
 a=rig.matrix_world;o=mail.matrix_world;deform=o.inverted()@a@rig.pose.bones['Head'].matrix@rig.data.bones['Head'].matrix_local.inverted()@a.inverted()@o
 m=np.array(deform);expected=base@m[:3,:3].T+m[:3,3]
 maximum_rigid=max(maximum_rigid,float(np.max(np.linalg.norm(all_mail[rigid]-expected,axis=1))))
 assert max(abs(v-w) for x,y in zip(mail.matrix_world,cap.matrix_world) for v,w in zip(x,y))<1e-6
 assert max(abs(v-w) for x,y in zip(mail.matrix_world,mixed.matrix_world) for v,w in zip(x,y))<1e-6
 if f%30==0:print('MAIL_COLLISION_COVERAGE',f,flush=True)
assert maximum_rigid<5e-6 and maximum_mixed<5e-6,(maximum_rigid,maximum_mixed)
record('proxy_checks.json',dict(candidate_sha256=r['candidate_sha256'],frames=[0,144],actual_displayed_mail_vertices_per_frame=len(mail.data.vertices),rigid_source_vertices=len(rigid),maximum_rigid_affine_error_m=maximum_rigid,maximum_mixed_surface_vertex_error_m=maximum_mixed,maximum_rigid_bind_outside_envelope_m=outside,passed=True,limits='Exact mixed original faces/weights and every native posed vertex checked. Rigid Head1 component covered in bind space by convex envelope, with identical affine native transformation verified across all145 frames. Conservative convex filling between links is an explicit physics approximation. Actual displayed mail/cloth intersections independently checked; no visible helmet changes.'))
print('MAIL_COLLISION_COVERAGE_PASSED',flush=True)
