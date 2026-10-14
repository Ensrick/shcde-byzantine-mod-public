"""Saved-source audit over full shooting clock; completion is not acceptance."""
import sys,json,hashlib
from pathlib import Path
import bpy,numpy as np
from mathutils.bvhtree import BVHTree
from mathutils import Vector
O=Path(__file__).resolve().parent;R=O.parents[3];P=R/'art/border_rider/review/shoulder_sling_r146'
sys.path[:0]=[str(R/'art/border_rider/review/soft_sling_shot_r156'),str(P),str(R/'art/border_rider/review/stowed_lance_r144'),str(R/'art/border_rider/review/equipment_idle_r136'),str(R/'art/border_rider/review/right_shoulder_carry_r150')]
import inspect_fitting as read,geometry_reader as geo,body_frame,propagate as preserve
from preservation_contract_g import host,material
sys.path.insert(0,str(O))
sys.path.insert(0,str(R/'art/border_rider/review/back_slide_r157'))
import torso_hull
from streaming_hash import install_streaming_sha
install_streaming_sha(read)
record_path=O/'build_standing_aim_3_B.json'
if not record_path.exists():record_path=O/'build_standing_aim_3_B_portable.json'
row=json.loads(record_path.read_bytes());src=R/row['source'];assert read.sha(src)==row['source_sha256'];bpy.ops.wm.open_mainfile(filepath=str(src));read.frame(691);tack_ref=geo.world(bpy.data.objects['BR_R89_Display_BR_Tack'])[0];names=list(row.get('original_material_fingerprints',{})) or row['original_material_names'];assert len(names)>0 and set(names)==set(bpy.data.materials.keys()),'Actual source material coverage differs from frozen receipt';mats={n:material(bpy.data.materials[n]) for n in names}
if 'original_material_fingerprints' in row:assert all(json.loads(json.dumps(v))==row['original_material_fingerprints'][n] for n,v in mats.items())
dest=R/row['candidate'];assert read.sha(dest)==row['candidate_sha256'];bpy.ops.wm.open_mainfile(filepath=str(dest));read.frame(691)
assert all(preserve.mesh_digest(bpy.data.objects[n])==v and host(bpy.data.objects[n])==row['original_host_fingerprints'][n] for n,v in row['original_mesh_fingerprints'].items());assert all(material(bpy.data.materials[n])==v for n,v in mats.items());aa=preserve.actions();assert all(aa.get(n)==v for n,v in row['original_action_fingerprints'].items())
for f,hashes in row['protected_samples'].items():
 read.frame(int(f));assert all(hashlib.sha256(geo.world(bpy.data.objects[n])[0].astype('<f4').tobytes()).hexdigest()==h for n,h in hashes.items())
assert not bpy.data.objects['BR_R89_Loop_Fitted_Cloth'].hide_render and bpy.data.objects['BR_R89_Loop_Fitted_Cloth'].visible_camera
parts=('R158_Carried_Lance','R158_Soft_Rifle_Sling','R158_Shaft_Cuffs');contacts={n:[] for n in parts};anchor_error=0.;rigidity=0.;basis=None;bearings=[];axes=[];bands=[]
hard_names={'BR_R89_Display_Kenchoo_Body_CC0_Gaits_PROOF','BR_R89_Display_Kenchoo_Sphere','BR_R89_Display_Kenchoo_Sphere.001','BR_R89_Display_Warrior_Part_Upper','BR_R89_Display_Warrior_Part_Skirt_L','BR_R89_Display_Warrior_Part_Skirt_R','BR_R89_Display_Warrior_Part_Leg_L','BR_R89_Display_Warrior_Part_Leg_R','BR_R89_Display_Male_Peasant_Arms'};assert hard_names.issubset(row['visible_original'])
hard_hits=[];back_gap_samples=[];times=[731.,741.,751.]
for j,f in enumerate(times):
 read.frame(f);guide,_=geo.world(bpy.data.objects['R158_Right_Side_Guide']);axis=guide[1]-guide[0];axis/=np.linalg.norm(axis);axes.append(axis);tp,tt=geo.world(bpy.data.objects['BR_R89_Display_BR_Tack']);rot,off,_=body_frame.fit(tack_ref,tp);side=np.array(json.loads((O/'back_support_recipe_standing_aim_3_B.json').read_bytes())['pivot_reference']);at_side=guide[0]+axis*((side[2]-guide[0,2])/axis[2]);anchor_error=max(anchor_error,float(np.linalg.norm(at_side-(rot@side+off))));at=guide[0]+axis*((1.24-guide[0,2])/axis[2]);bearings.append((rot.T@(at-off)).tolist())
 meshparts={}
 for name in parts:
  p,t=geo.world(bpy.data.objects[name]);meshparts[name]=(p,BVHTree.FromPolygons(p,t,all_triangles=True),p.min(0),p.max(0))
 p=meshparts[parts[0]][0];dist=np.linalg.norm(p[:,None]-p[None,:],axis=2)
 if basis is None:basis=dist
 rigidity=max(rigidity,float(abs(dist-basis).max()))
 centers=meshparts[parts[1]][0].reshape(-1,4,3).mean(1);tangent=np.diff(centers,axis=0);tangent/=np.linalg.norm(tangent,axis=1)[:,None];turn=float(np.degrees(np.arccos(np.clip((tangent[1:]*tangent[:-1]).sum(1),-1,1))).max());bands.append(turn)
 at_hits={n:[] for n in parts}
 for name in row['visible_original']:
  p,t=geo.world(bpy.data.objects[name]);lo=p.min(0);hi=p.max(0);possible=[(n,m) for n,m in meshparts.items() if not(np.any(m[3]<lo) or np.any(m[2]>hi))]
  if not possible:continue
  tree=BVHTree.FromPolygons(p,t,all_triangles=True)
  if name=='BR_R89_Display_Warrior_Part_Upper':
   hp,ht=torso_hull.hull(bpy.data.objects,geo.world,np.eye(3),np.zeros(3));backtree=BVHTree.FromPolygons(hp,ht,all_triangles=True)
   gap=min(float(backtree.find_nearest(Vector(guide[0]+axis*((z-guide[0,2])/axis[2])))[3]) for z in np.linspace(1.72,2.04,17))
   back_gap_samples.append({'frame':f,'nearest_torso_back_centerline_gap_m':gap})
  for n,m in possible:
   hits=m[1].overlap(tree)
   if hits:
    at_hits[n].append({'name':name,'triangle_pairs':len(hits)})
    if n=='R158_Carried_Lance' and name in hard_names:hard_hits.append({'frame':f,'mesh':name,'triangle_pairs':len(hits)})
 for name,hits in at_hits.items():
  if hits:contacts[name].append({'frame':f,'hits':hits})
 if j%40==0:print('## R158 AUDIT',j,'hard',len(hard_hits),'contacts',{n:len(v) for n,v in contacts.items()},flush=True)
bearings=np.array(bearings);angle=float(np.degrees(np.arccos(np.clip((np.array(axes[:-1])*np.array(axes[1:])).sum(1),-1,1))).max())
report={'source_sha256':row['candidate_sha256'],'sample_count':len(times),'original_preservation':True,'original_meshes':len(row['original_mesh_fingerprints']),'original_materials':len(mats),'original_action_records':len(row['original_action_fingerprints']),'evaluated_actor_poses':len(row['protected_samples']),'evaluated_actor_meshes_per_pose':len(next(iter(row['protected_samples'].values()))),'original_cape_visible':True,'complete_hard_guard_meshes':sorted(hard_names),'hard_lance_body_horse_hits':hard_hits,'contacts':contacts,'max_saddle_side_contact_error_m':anchor_error,'rigidity_error_m':rigidity,'right_side_bearing_x_range': [float(bearings[:,0].min()),float(bearings[:,0].max())],'largest_sample_axis_step_deg':angle,'max_sling_centerline_bend_deg':max(bands),'numeric_carry_pass':anchor_error<.0005 and rigidity<.00001 and not hard_hits and float(bearings[:,0].max())<-.22,'strict_contact_pass':not any(contacts.values()),'author_review':'pending','installed':False,'limits':'Complete standing_aim_3 source clock only. Original cape contacts remain explicit. No independent gait clocks, other aims, coats/shields/layers/export/runtime/live QA acceptance. Sling is fitted geometric drape, not free native physics.'}
report['back_contact_samples']=back_gap_samples;report['largest_nearest_torso_back_centerline_gap_m']=max(x['nearest_torso_back_centerline_gap_m'] for x in back_gap_samples);report['median_nearest_torso_back_centerline_gap_m']=float(np.median([x['nearest_torso_back_centerline_gap_m'] for x in back_gap_samples]))
(O/'probe_contacts_standing_aim_3_B.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8');print('## R158 AUDIT COMPLETE',report['numeric_carry_pass'],'strict',report['strict_contact_pass'],'back gap',report['largest_nearest_torso_back_centerline_gap_m'],flush=True)

print(json.dumps({"hard_hits":hard_hits,"gap":report["largest_nearest_torso_back_centerline_gap_m"]}),flush=True)
