"""Independently reopen candidate: donor poses, protected assets and contacts."""
import bpy,json,sys,gc,math
from pathlib import Path
from mathutils import Matrix,Quaternion
from mathutils.bvhtree import BVHTree
HERE=Path(__file__).resolve().parent;REPO=HERE.parents[3]
sys.path[:0]=[str(REPO/'art/vanguard/relaxed_sword_candidate'),str(REPO/'art/tools'),str(REPO/'art/reference_workflow/checks')]
import hashlib
import anim_cookbook as ac,gear_kit as gk,compare_preservation as cp
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
m=json.loads((HERE/'manifest.json').read_text(encoding='utf-8'));donor=json.loads((HERE.parent/'victory_r118/source_capture.json').read_text(encoding='utf-8'))
categories={};counts={}
for label,path in [('source',m['source_scene']),('candidate',m['scene'])]:
 bpy.ops.wm.read_factory_settings(use_empty=True);gc.collect();bpy.ops.wm.open_mainfile(filepath=path)
 assert sha(path)==m['source_sha256' if label=='source' else 'sha256']
 snap,unsupported=cp.snapshot('Shared_Humanoid_CC0_Rig')
 assert all(r['path']=='images/Render Result' and r['reason']=='unpacked_or_generated_image_pixels_not_hashed' for r in unsupported),unsupported
 categories[label]={k:cp.digest(snap[k]) for k in ('meshes','materials','rig')}
 categories[label]['authored_images']=cp.digest({n:v for n,v in snap['images'].items() if n!='Render Result'})
 counts[label]={k:len(snap[k]) for k in ('meshes','materials')};del snap;gc.collect()
assert categories['source']==categories['candidate'],categories
rig=bpy.data.objects[m['rig']];ps=rig.pose.bones;scene=bpy.context.scene;ac.play(rig,bpy.data.actions[m['action']])
key_rows=[]
for row in m['body_key_rows']:
 scene.frame_set(row['frame']);bpy.context.view_layer.update()
 err=max(abs(a-b) for n,v in donor['poses'][str(row['source_phase'])].items() for ra,rb in zip(ps[n].matrix,v['matrix']) for a,b in zip(ra,rb))
 assert err<4e-5,(row,err)
 key_rows.append({**row,'reopened_body_matrix_error':err})
def tree(n):
 v,t=gk.world_mesh(bpy.data.objects[n]);assert len(v) and len(t),n
 return BVHTree.FromPolygons(v.tolist(),t.tolist(),all_triangles=True)
def weighted(n,bone):
 o=bpy.data.objects[n];ev=o.evaluated_get(bpy.context.evaluated_depsgraph_get());mesh=ev.to_mesh();mesh.calc_loop_triangles();group=o.vertex_groups.get(bone)
 if group is None:ev.to_mesh_clear();return None,0
 ids={v.index for v in mesh.vertices if sum(g.weight for g in v.groups if g.group==group.index)>.7}
 tris=[list(t.vertices) for t in mesh.loop_triangles if all(i in ids for i in t.vertices)]
 verts=[ev.matrix_world@v.co for v in mesh.vertices];ev.to_mesh_clear()
 return (BVHTree.FromPolygons(verts,tris,all_triangles=True) if tris else None),len(tris)
props=['Vanguard_Sword','Vanguard_Kite_Shield'];targets=['Male_Peasant_Feet','Male_Peasant_Legs','Vanguard_War_Helmet','Vanguard_Fantasy_Scale_Torso_Skirt_R17']
mounts={n:[list(r) for r in bpy.data.objects[n].matrix_basis] for n in props};coverage={};rows=[];previous=None
for i in range(169):
 f=1+i*.5;scene.frame_set(int(f),subframe=f%1);bpy.context.view_layer.update()
 ferr=max(min(ps[n].rotation_quaternion.rotation_difference(Quaternion(v['q'])).angle,abs(2*math.pi-ps[n].rotation_quaternion.rotation_difference(Quaternion(v['q'])).angle)) for n,v in m['finger_pose'].items());assert ferr<1e-5,(f,ferr)
 arm_pose={n:p.matrix.to_quaternion() for n,p in ps.items()};step=max((min(q.rotation_difference(previous[n]).angle,abs(2*math.pi-q.rotation_difference(previous[n]).angle)) for n,q in arm_pose.items()),default=0) if previous else 0;previous=arm_pose
 ts={n:tree(n) for n in targets};pt={n:tree(n) for n in props};hits={}
 for n,tr in pt.items():
  pairs={k:len(tr.overlap(t)) for k,t in ts.items()};pairs={k:v for k,v in pairs.items() if v}
  if pairs:hits[n]=pairs
 sword_shield=len(pt[props[0]].overlap(pt[props[1]]))
 for bone in ('hand_r','lowerarm_r','hand_l','lowerarm_l'):
  side=bone[-1].upper();names=['Male_Peasant_Arms']
  if bone.startswith('lowerarm'):names += [f'Byzantine_Padded_Sleeve_{side}',f'Vanguard_Leather_Scale_Arms_R24_{side}']
  total=0
  for n in names:
   o=bpy.data.objects.get(n)
   if not o or o.hide_render:continue
   tr,count=weighted(n,bone);coverage[n+'/'+bone]=count;total+=count
   if tr:
    pairs={k:len(tr.overlap(t)) for k,t in ts.items()};pairs={k:v for k,v in pairs.items() if v}
    if pairs:hits[n+'/'+bone]=pairs
  assert total,('Empty visible arm coverage',bone)
 mount_error=max(abs(a-b) for n in props for ra,rb in zip(bpy.data.objects[n].matrix_basis,mounts[n]) for a,b in zip(ra,rb));assert mount_error<1e-6
 foot=gk.world_mesh(bpy.data.objects['Male_Peasant_Feet'])[0]
 rows.append({'frame':f,'finger_error_rad':ferr,'joint_half_frame_step_deg':math.degrees(step),'mount_error':mount_error,'foot_min_z':float(foot[:,2].min()),'sword_shield_pairs':sword_shield,'surface_hits':hits})
 if i%40==0:print('R119 equipped check',f,hits,flush=True)
result={'sha256':m['sha256'],'source_sha256':m['source_sha256'],'categories':categories,'counts':counts,'protected_assets_equal':True,'donor_keys':key_rows,'samples':len(rows),'coverage':coverage,'rows':rows,
 'gates_passed':all(not r['surface_hits'] and not r['sword_shield_pairs'] for r in rows),
 'scope':'Exact reopened25 body matrices at29 original table/recovery keys;40 original fists unchanged; authored meshes/materials/images/native rest rig exact.169 half-frame evaluated sword/shield and actual visible forearm/hand surface checks against torso, helmet, boots and legs; rigid mounts preserved. Intentional grasp excluded; no continuous collision, complete containment or clinical joint certification. Native migration, idle transitions and game cadence pending.'}
(HERE/'saved_checks.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8')
assert result['gates_passed'],[(r['frame'],r['surface_hits'],r['sword_shield_pairs']) for r in rows if r['surface_hits'] or r['sword_shield_pairs']]
print('R119 full preservation/donor/fist/mount/contact checks passed.',flush=True)
