"""Actual forearm/armor intersections plus rounded body-volume arm clearance."""
from pathlib import Path
F=Path(__file__).resolve();p=F.parent.parent/'tilted_guard_r5.py';__file__=str(p)
exec(compile(p.read_text().split("\nif MODE=='build':")[0],str(p),'exec'))
__file__=str(F);ROOT=F.parent
from mathutils.bvhtree import BVHTree
OLD=ROOT.parent/'strike_r14'
meta=json.loads(((OLD if MODE=='baseline' else ROOT)/'manifest.json').read_text())
ac.play(rig,bpy.data.actions[meta['action']]);body=bpy.data.objects['Male_Peasant_Arms']
region={}
for s in 'lr':
 groups={g.index for g in body.vertex_groups if g.name in ['lowerarm_'+s,'hand_'+s,'LORD_R7_TwistSkin' if s=='l' else 'LORD_R8_R_TwistSkin']}
 assert groups,('empty forearm group',s)
 region[s]=np.array([sum(w.weight for w in v.groups if w.group in groups)>.6 for v in body.data.vertices])
 assert np.count_nonzero(region[s])>50
rows=[]
for f in np.arange(0,44.01,.5):
 scene.frame_set(int(f),subframe=float(f%1));bpy.context.view_layer.update()
 armor=bpy.data.objects['Lord_R14_Lamellar_Torso'];vertices,tri=gk.world_mesh(armor);tree=gk.world_bvh(armor)
 left=(rig.pose.bones['upperarm_l'].head-rig.pose.bones['upperarm_r'].head).normalized()
 up=(rig.pose.bones['Head'].head-rig.pose.bones['pelvis'].head).normalized();forward=left.cross(up).normalized();axes=np.column_stack([left,forward,up])
 center=vertices.mean(0);local=(vertices-center)@axes;low=local.min(0);high=local.max(0);center+=axes@((low+high)*.5);radii=(high-low)*.5
 row={'frame':float(f),'arms':{},'torso_radii':radii.tolist()}
 av,at=gk.world_mesh(body);assert len(av)==len(body.data.vertices)
 for s in 'lr':
  subset=at[np.all(region[s][at],axis=1)];assert len(subset)>20
  arms=BVHTree.FromPolygons(av.tolist(),subset.tolist(),all_triangles=True)
  segments=[]
  S,E,W=[bindings.forward_height(rig.matrix_world@rig.pose.bones[n+'_'+s].head) for n in ['upperarm','lowerarm','hand']]
  for A,B,r,ts in [(S,E,.050,np.linspace(.45,1,6)),(E,W,.048,np.linspace(0,1,9))]:
   pts=np.array([A.lerp(B,float(t)) for t in ts]);q=(pts-center)@axes;segments.extend(np.linalg.norm(q/(radii+r),axis=1).tolist())
  row['arms'][s]={'forearm_triangles':len(subset),'forearm_armor_triangle_pairs':len(arms.overlap(tree)),'minimum_body_capsule_ratio':min(segments)}
 row['torso_axis']=list((rig.pose.bones['spine_03'].head-rig.pose.bones['pelvis'].head).normalized());rows.append(row)
 print('## Arm body audit',f,{s:row['arms'][s] for s in 'lr'},flush=True)
report={'scene_sha256':sha(bpy.data.filepath),'script_sha256':sha(F),'rows':rows,'coverage':'89 whole-action half-frame samples; actual lower-arm weighted surface vs torso armor, conservative sampled arm capsule vs armor-fitted ellipsoid; upper 45% shoulder attachment excluded','limitations':['surface overlap does not detect full containment; proxy supplements it','rounded body proxy may conservatively reject valid near-surface poses','cloth/cuff and upper-arm skin strain require separate visual inspection'],'author_approval':'pending'}
(ROOT/('rejected_r14_contact_audit.json' if MODE=='baseline' else 'contact_audit.json')).write_text(json.dumps(report,indent=2))
if MODE=='baseline':
 assert any(a['forearm_armor_triangle_pairs']>0 for row in rows for a in row['arms'].values()),'Negative regression failed to detect the rejected clipping'
else:
 assert all(a['forearm_armor_triangle_pairs']==0 for row in rows for a in row['arms'].values()),'Forearm still crosses torso armor; reject this candidate'
