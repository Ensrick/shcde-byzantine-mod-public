"""Reopened equipped idle: protected whole-body curves, fists and actual contacts."""
import bpy,json,hashlib,sys,gc,ast,math
import numpy as np
from pathlib import Path
from mathutils import Matrix,Vector
from mathutils.bvhtree import BVHTree
HERE=Path(__file__).resolve().parent;REPO=HERE.parents[3]
sys.path[:0]=[str(REPO/'art/tools'),str(REPO/'art/reference_workflow/checks'),str(REPO/'art/vanguard/relaxed_sword_candidate')]
import anim_cookbook as ac,compare_preservation as cp,gear_kit as gk
m=json.loads((HERE/'manifest.json').read_text(encoding='utf-8'));sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
helper=HERE.parent/'javelin_attentive_r108/verify.py';tree=ast.parse(helper.read_text());exec(compile(ast.Module(body=[n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=='curves'],type_ignores=[]),str(helper),'exec'))
data={};frames=[1+i*.5 for i in range(313)]
for label,path,digest,action in [('source',m['source_scene'],m['source_sha256'],m['source_action']),('candidate',m['scene'],m['sha256'],m['action'])]:
 assert sha(path)==digest
 bpy.ops.wm.read_factory_settings(use_empty=True);gc.collect();bpy.ops.wm.open_mainfile(filepath=path)
 rig=bpy.data.objects[m['rig']];ac.play(rig,bpy.data.actions[action]);bpy.context.scene.frame_set(1);bpy.context.view_layer.update()
 snap,unsupported=cp.snapshot('Shared_Humanoid_CC0_Rig');assert all(r['path']=='images/Render Result' for r in unsupported),unsupported
 categories={k:cp.digest(snap[k]) for k in ('meshes','materials','rig')};categories['images']=cp.digest({n:v for n,v in snap['images'].items() if n!='Render Result'});del snap;gc.collect()
 transforms={o.name:{'basis':[list(r) for r in o.matrix_basis],'hidden':o.hide_render,'parent':o.parent.name if o.parent else None,'bone':o.parent_bone,'parent_type':o.parent_type,'inverse':[list(r) for r in o.matrix_parent_inverse]} for o in bpy.data.objects}
 poses=[]
 for i,f in enumerate(frames):
  bpy.context.scene.frame_set(int(f),subframe=f%1);bpy.context.view_layer.update()
  poses.append({n:[list(r) for r in p.matrix_basis] for n,p in rig.pose.bones.items()})
  if i%100==0:print('R121 source preservation',label,f,flush=True)
 data[label]={'categories':categories,'transforms':transforms,'poses':poses,'curves':curves(bpy.data.actions[action])}
assert data['source']['categories']==data['candidate']['categories']
assert all(data['candidate']['curves'].get(k)==v for k,v in data['source']['curves'].items() if k[0] not in m['allowed_changed_paths'])
visibility={v['object']:v['after'] for v in m['visibility_changes']}
for n,src in data['source']['transforms'].items():
 cand=data['candidate']['transforms'][n]
 assert cand['hidden']==visibility.get(n,src['hidden']),(n,'visibility')
 if n!='Vanguard_Sword':assert cand=={**src,'hidden':visibility.get(n,src['hidden'])},(n,'unrelated object transform')
 else:
  assert cand['bone']==m['sword_mount']['parent_bone'] and cand['parent']==m['rig']
  assert max(abs(a-b) for ra,rb in zip(cand['basis'],m['sword_mount']['basis']) for a,b in zip(ra,rb))<1e-6
maxpose=0
for src,cand in zip(data['source']['poses'],data['candidate']['poses']):
 for n,want in src.items():
  want=m['carry_local_bases'].get(n,want)
  maxpose=max(maxpose,max(abs(a-b) for ra,rb in zip(cand[n],want) for a,b in zip(ra,rb)))
assert maxpose<2e-5,maxpose
rig=bpy.data.objects[m['rig']];scene=bpy.context.scene
def tree(n):
 v,t=gk.world_mesh(bpy.data.objects[n]);assert len(v) and len(t),n
 return BVHTree.FromPolygons(v.tolist(),t.tolist(),all_triangles=True)
def weighted(n,bone):
 o=bpy.data.objects[n];ev=o.evaluated_get(bpy.context.evaluated_depsgraph_get());mesh=ev.to_mesh();mesh.calc_loop_triangles();group=o.vertex_groups.get(bone)
 if group is None:ev.to_mesh_clear();return None,0
 ids={v.index for v in mesh.vertices if sum(g.weight for g in v.groups if g.group==group.index)>.7};tris=[list(t.vertices) for t in mesh.loop_triangles if all(i in ids for i in t.vertices)];verts=[ev.matrix_world@v.co for v in mesh.vertices];ev.to_mesh_clear()
 return (BVHTree.FromPolygons(verts,tris,all_triangles=True) if tris else None),len(tris)
targets=['Male_Peasant_Feet','Male_Peasant_Legs','Vanguard_War_Helmet','Vanguard_Fantasy_Scale_Torso_Skirt_R17'];props=['Vanguard_Sword','Vanguard_Kite_Shield'];coverage={};rows=[]
scene.frame_set(1);bpy.context.view_layer.update();mounts={n:[list(r) for r in bpy.data.objects[n].matrix_basis] for n in props};relative=(rig.matrix_world@rig.pose.bones['hand_r'].matrix).inverted()@bpy.data.objects['Vanguard_Sword'].matrix_world
for i,f in enumerate(frames):
 scene.frame_set(int(f),subframe=f%1);bpy.context.view_layer.update();ts={n:tree(n) for n in targets};pt={n:tree(n) for n in props};hits={}
 for n,tr in pt.items():
  pairs={k:len(tr.overlap(t)) for k,t in ts.items()};pairs={k:v for k,v in pairs.items() if v}
  if pairs:hits[n]=pairs
 pair=len(pt[props[0]].overlap(pt[props[1]]))
 for bone in ('hand_r','lowerarm_r','hand_l','lowerarm_l'):
  side=bone[-1].upper();names=['Male_Peasant_Arms']
  if bone.startswith('lowerarm'):names += [f'Byzantine_Padded_Sleeve_{side}',f'Vanguard_Leather_Scale_Arms_R24_{side}']
  total=0
  for n in names:
   o=bpy.data.objects.get(n)
   if not o or o.hide_render:continue
   tr,count=weighted(n,bone);coverage[n+'/'+bone]=count;total+=count
   if tr:
    overlaps={k:len(tr.overlap(t)) for k,t in ts.items()};overlaps={k:v for k,v in overlaps.items() if v}
    if overlaps:hits[n+'/'+bone]=overlaps
  assert total,('No visible arm coverage',bone)
 o=bpy.data.objects['Vanguard_Sword'];rel=(rig.matrix_world@rig.pose.bones['hand_r'].matrix).inverted()@o.matrix_world
 grip=max(abs(a-b) for ra,rb in zip(rel,relative) for a,b in zip(ra,rb));assert grip<2e-5
 shield=bpy.data.objects['Vanguard_Kite_Shield'];vs=[v.co for v in shield.data.vertices];low=min(vs,key=lambda v:v.z);high=max(vs,key=lambda v:v.z);upright=(shield.matrix_world@high-shield.matrix_world@low).z;assert upright>.4
 mount=max(abs(a-b) for n in props for ra,rb in zip(bpy.data.objects[n].matrix_basis,mounts[n]) for a,b in zip(ra,rb));assert mount<1e-6
 rows.append({'frame':f,'surface_hits':hits,'sword_shield_pairs':pair,'sword_grip_matrix_error':grip,'mount_error':mount,'kite_tip_below_broad_top_m':upright})
 if i%78==0:print('R121 equipped contact',f,hits,flush=True)
loop=max(abs(a-b) for n in data['candidate']['poses'][0] for ra,rb in zip(data['candidate']['poses'][0][n],data['candidate']['poses'][-1][n]) for a,b in zip(ra,rb));assert loop<2e-5,loop
result={'sha256':m['sha256'],'samples':313,'categories':data['candidate']['categories'],'protected_meshes_materials_rest_rig_images_exact':True,'protected_source_curves_exact':True,'maximum_local_pose_error':maxpose,'loop_endpoint_error':loop,'original_fingers_preserved':40,'coverage':coverage,'rows':rows,'gates_passed':all(not r['surface_hits'] and not r['sword_shield_pairs'] for r in rows),'limits':'Whole source curves and original fists preserved; entire right chain exactly from approved carry. Sampled actual visible arms/weapon/shield contacts against listed torso/helmet/legs/feet; intentional grasp excluded. Not continuous collision/containment/clinical ROM, native mapping or game acceptance.'}
(HERE/'saved_checks.json').write_text(json.dumps(result,indent=2)+'\n')
assert result['gates_passed'],[(r['frame'],r['surface_hits'],r['sword_shield_pairs']) for r in rows if r['surface_hits'] or r['sword_shield_pairs']][:5]
print('R121 complete saved preservation/grip/direction/contact/loop checks passed',flush=True)
