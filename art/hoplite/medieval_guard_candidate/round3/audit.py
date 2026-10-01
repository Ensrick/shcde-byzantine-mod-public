"""Reopen R3: protected data, entire armor contacts, articulated seating and calibrated wrist."""
import sys,json,math,itertools
from pathlib import Path
import bpy,numpy as np
from mathutils import Vector,Quaternion
from mathutils.bvhtree import BVHTree
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from build import sha,b1,rs,PART,ALLOWED,beard_variant,TORSO
m=json.loads((HERE/'manifest.json').read_text());assert sha(bpy.data.filepath)==m['candidate_sha256']
assert sha(m['source'])==m['source_sha256']
protected=[o for o in bpy.data.objects if o.name not in ALLOWED]
assert beard_variant.protected_digest(protected)==m['protected_object_sha256']
ctx=b1.Ctx();saved=b1.capture(ctx.rig);obj=bpy.data.objects[PART]
with bpy.data.libraries.load(m['source'],link=False) as (src,dst):dst.objects=[PART,'Hoplite_Guard_Undershirt',b1.RIG]
old,oldshirt,oldrig=dst.objects
for mod in old.modifiers:
 if mod.type=='ARMATURE':mod.object=ctx.rig
old.parent=ctx.rig;old.matrix_parent_inverse=obj.matrix_parent_inverse;old.matrix_basis=obj.matrix_basis
assert len(obj.data.vertices)==67905 and len(obj.data.polygons)==67844
assert [tuple(p.vertices) for p in obj.data.polygons]==[tuple(p.vertices) for p in old.data.polygons]
assert [p.material_index for p in obj.data.polygons]==[p.material_index for p in old.data.polygons]
assert np.array_equal(np.array([list(u.uv) for u in obj.data.uv_layers.active.data]),np.array([list(u.uv) for u in old.data.uv_layers.active.data]))
for name in ('guard_source_vertex','guard_source_face','guard_source_component'):
 assert [v.value for v in obj.data.attributes[name].data]==[v.value for v in old.data.attributes[name].data]
for b in ctx.rig.data.bones:
 assert list(map(list,b.matrix_local))==list(map(list,oldrig.data.bones[b.name].matrix_local))
for b in ctx.rig.pose.bones:
 before=oldrig.pose.bones[b.name]
 assert tuple(b.location)==tuple(before.location) and tuple(b.scale)==tuple(before.scale)
 if b.name!='hand_l':assert tuple(b.rotation_quaternion)==tuple(before.rotation_quaternion),b.name
shirt=bpy.data.objects['Hoplite_Guard_Undershirt']
for v,o in zip(shirt.data.vertices,oldshirt.data.vertices):
 assert abs(v.co.x-o.co.x/.8)<1e-6 and abs(v.co.y-o.co.y/.8)<1e-6 and abs(v.co.z-(1.+(o.co.z-1.)/.97))<1e-6
 assert [(g.group,g.weight) for g in v.groups]==[(g.group,g.weight) for g in o.groups]
actions={}
for label,r in m['actions'].items():
 path=Path(r['candidate']);original=HERE.parents[1]/'actions'/r['source']
 assert sha(path)==r['candidate_sha256'] and sha(original)==r['source_sha256']
 a=json.loads(path.read_text());b=json.loads(original.read_text())
 act=r['action']
 if label!='rest':
  del a['meta']['guard_r3_left_wrist']
  a['actions'][act]['rotation_quaternion']['hand_l']=b['actions'][act]['rotation_quaternion']['hand_l']
 assert a==b,'A channel other than hand_l changed'
 actions[label]=rs.load_block({'blocks':{'clip':{'source':'../medieval_guard_candidate/round3/'+label+'.json','action':act}}},'clip')[0]
names={g.index:g.name for g in obj.vertex_groups};cs=np.array([c.value for c in obj.data.attributes['guard_source_component'].data])
fixed_belt=np.where(cs>=443)[0];assert len(fixed_belt)==2122
for i in fixed_belt:
 assert tuple(obj.data.vertices[i].co)==tuple(old.data.vertices[i].co)
 assert [(g.group,g.weight) for g in obj.data.vertices[i].groups]==[(g.group,g.weight) for g in old.data.vertices[i].groups]
fixed_lower=[v.index for v in old.data.vertices if cs[v.index] not in set(range(108,146))-{113,132} and v.co.z<=1.01]
assert fixed_lower
assert max((obj.data.vertices[i].co-old.data.vertices[i].co).length for i in fixed_lower)<1e-7
obj.data.calc_loop_triangles();tc=np.array([cs[t.vertices[0]] for t in obj.data.loop_triangles])
armsobj=bpy.data.objects['Male_Peasant_Arms'];armsobj.data.calc_loop_triangles()
an={g.index:g.name for g in armsobj.vertex_groups}
armregions=[]
for tri in armsobj.data.loop_triangles:
 regions={'proximal':0.,'forearm':0.,'hand_and_digits':0.}
 for i in tri.vertices:
  for g in armsobj.data.vertices[i].groups:
   name=an[g.group]
   region='proximal' if name.startswith(('upperarm','clavicle','spine','neck')) else 'forearm' if name.startswith('lowerarm') else 'hand_and_digits'
   regions[region]+=g.weight
 armregions.append(max(regions,key=regions.get))
assert all(armregions.count(n)>0 for n in ('proximal','forearm','hand_and_digits'))
rigid=set(m['changes']['rigid_components'])|set(range(443,450))
edges=np.array([tuple(e.vertices) for e in obj.data.edges]);select=np.array([cs[a]==cs[b] and cs[a] in rigid for a,b in edges]);edges=edges[select]
rest=np.array([list(v.co) for v in obj.data.vertices]);length=np.linalg.norm(rest[edges[:,0]]-rest[edges[:,1]],axis=1);nonzero=length>1e-5
for c in rigid:
 ids=np.where(cs==c)[0];assert len(ids)>0
 rows=[{names[g.group]:g.weight for g in obj.data.vertices[i].groups if g.weight>1e-7} for i in ids]
 assert all(row==rows[0] for row in rows),'Nonrigid lamella'
# Evaluate the actual original torso including its hidden upper garment, not the skirt-only mask.
body=bpy.data.objects['Male_Peasant_Body'];ref=body.copy();ref.data=body.data.copy();bpy.context.scene.collection.objects.link(ref)
for mod in list(ref.modifiers):
 if mod.type=='MASK':ref.modifiers.remove(mod)
ref.data.calc_loop_triangles();bn={g.index:g.name for g in ref.vertex_groups}
bodytri=[tuple(t.vertices) for t in ref.data.loop_triangles if t.material_index==1 and all(sum(g.weight for g in ref.data.vertices[i].groups if bn[g.group] in TORSO)>.55 for i in t.vertices)]
points=np.array([list(ref.matrix_world@v.co) for v in ref.data.vertices]);tree=BVHTree.FromPolygons(points.tolist(),bodytri,all_triangles=True)
landmarks=[]
oldlandmarks=[]
for c in sorted(set(m['changes']['rigid_components'])):
 ids=np.where(cs==c)[0];center=rest[ids].mean(0);world=obj.matrix_world@Vector(center)
 hit,_,face,_=tree.find_nearest(world);a,b,cidx=bodytri[face];A=points[a];B=points[b];C=points[cidx]
 bary=np.linalg.lstsq(np.stack((B-A,C-A),axis=1),np.array(hit)-A,rcond=None)[0]
 landmarks.append((ids,(a,b,cidx),np.array([1.-sum(bary),*bary]),np.array(world)-np.array(hit)))
 originalcenter=sum((old.matrix_world@old.data.vertices[int(i)].co for i in ids),Vector())/len(ids)
 ohit,_,oface,_=tree.find_nearest(originalcenter);oa,ob,oc=bodytri[oface]
 oldbary=np.linalg.lstsq(np.stack((points[ob]-points[oa],points[oc]-points[oa]),axis=1),np.array(ohit)-points[oa],rcond=None)[0]
 oldlandmarks.append((ids,(oa,ob,oc),np.array([1.-sum(oldbary),*oldbary]),np.array(originalcenter)-np.array(ohit)))
report={'candidate_sha256':m['candidate_sha256'],'protected_objects_and_pose_preserved':True,'donor_topology_uv_materials_source_ids_preserved':True,
        'original_skirt_helmet_beard_arm_geometry_and_finger_pose_preserved':True,'actions_only_hand_l_changed':True,
        'rigid_lamella_components':len(m['changes']['rigid_components']),'actual_torso_reference_triangles':len(bodytri),'samples':[],
        'coverage':'All 16 run and walk phases, their cyclic halfway poses, plus relaxed rest 20. Entire armor versus actual arms, classified by actual skin weights into proximal sleeve, forearm, hand/digits; calibrated wrist-to-knuckle direction for walk/run only; rest hand unchanged; lamella edge rigidity and lamella-center displacement relative to its original torso surface. Discrete checks do not certify continuous freedom or author approval. Contact counts include concealed contacts.'}
for label in ('rest','walk','run'):
 poses=actions[label];keys=[20] if label=='rest' else sorted(poses)
 for index,phase in enumerate(keys):
  fractions=(0.,) if label=='rest' else (0.,.5)
  for frac in fractions:
   p=poses[phase] if frac==0 else b1.interp([poses[phase],poses[keys[(index+1)%len(keys)]]],.5)
   b1.apply_pose(ctx,p);co,tris=b1.gk.world_mesh(obj)
   distortion=float(np.max(abs(np.linalg.norm(co[edges[:,0]]-co[edges[:,1]],axis=1)[nonzero]/length[nonzero]-1)))
   assert distortion<.001,distortion
   bodyco,_=b1.gk.world_mesh(ref)
   drift=[]
   for ids,bodyids,bary,restgap in landmarks:
    delta=co[ids].mean(0)-np.sum(bodyco[list(bodyids)]*bary[:,None],axis=0)
    drift.append(abs(float(np.linalg.norm(delta)-np.linalg.norm(restgap))))
   lo=ctx.rig.pose.bones['lowerarm_l'];ha=ctx.rig.pose.bones['hand_l']
   knuckle=sum((ctx.rig.pose.bones[n+'_01_l'].head for n in ('index','middle','ring','pinky')),Vector())/4
   bend=math.degrees((knuckle-ha.head).angle(lo.tail-lo.head))
   if label!='rest':assert bend<.1,bend
   arms,at=b1.gk.world_mesh(bpy.data.objects['Male_Peasant_Arms']);armtree=BVHTree.FromPolygons(arms.tolist(),at.tolist(),all_triangles=True)
   contacts=BVHTree.FromPolygons(co.tolist(),tris.tolist(),all_triangles=True).overlap(armtree)
   counts={}
   for t in {a for a,b in contacts}:c=int(tc[t]);counts[c]=counts.get(c,0)+1
   region_counts={n:sum(armregions[b]==n for a,b in contacts) for n in ('proximal','forearm','hand_and_digits')}
   row={'action':label,'phase':phase+frac,'whole_armor_arm_pairs':len(contacts),'contacted_components':counts,
        'arm_contact_regions':region_counts,
        'calibrated_left_palm_bend_deg':bend,'rigid_lamella_edge_error_max':distortion,
        'lamella_torso_gap_length_change_m_max':max(drift),'lamella_torso_gap_length_change_m_median':float(np.median(drift))}
   # Compare the rejected R2 using the original left wrist channel and exact old geometry.
   olddata=json.loads((HERE.parents[1]/'actions'/m['actions'][label]['source']).read_text())
   origposes=rs.load_block({'blocks':{'clip':{'source':m['actions'][label]['source'],'action':m['actions'][label]['action']}}},'clip')[0]
   original=origposes[phase] if frac==0 else b1.interp([origposes[phase],origposes[keys[(index+1)%len(keys)]]],.5)
   b1.apply_pose(ctx,original);oc,ot=b1.gk.world_mesh(old);aa,aat=b1.gk.world_mesh(bpy.data.objects['Male_Peasant_Arms'])
   row['rejected_r2_whole_armor_arm_pairs']=len(BVHTree.FromPolygons(oc.tolist(),ot.tolist(),all_triangles=True).overlap(BVHTree.FromPolygons(aa.tolist(),aat.tolist(),all_triangles=True)))
   oldbody,_=b1.gk.world_mesh(ref);old_drift=[]
   for ids,bodyids,bary,restgap in oldlandmarks:
    delta=oc[ids].mean(0)-np.sum(oldbody[list(bodyids)]*bary[:,None],axis=0)
    old_drift.append(abs(float(np.linalg.norm(delta)-np.linalg.norm(restgap))))
   row['rejected_r2_lamella_torso_gap_length_change_m_max']=max(old_drift)
   report['samples'].append(row)
b1.apply_pose(ctx,saved);assert beard_variant.protected_digest(protected)==m['protected_object_sha256']
(HERE/'audit.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
print('## R3 audit',len(report['samples']),'poses; maximum palm bend',max(r['calibrated_left_palm_bend_deg'] for r in report['samples']),flush=True)
print('## Entire armor arm contacts before/after',{k:max(r[k] for r in report['samples']) for k in ('rejected_r2_whole_armor_arm_pairs','whole_armor_arm_pairs')},flush=True)
print('## Max lamella/torso gap drift',max(r['lamella_torso_gap_length_change_m_max'] for r in report['samples']),flush=True)
