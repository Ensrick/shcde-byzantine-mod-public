"""Saved native scene audit. Exit zero means completed, not a contact pass."""
import os,sys,json,hashlib
from pathlib import Path
import bpy,numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
O=Path(__file__).resolve().parent;R=O.parents[3]
sys.path[:0]=[str(R/'art/border_rider/review/stowed_lance_r144'),str(R/'art/border_rider/review/equipment_idle_r136'),str(R/'art/border_rider/review/shoulder_sling_r146'),str(R/'art/border_rider/review/right_shoulder_carry_r150')]
import inspect_fitting as read,geometry_reader as geo,propagate as preserve,body_frame
from preservation_contract_g import host,material
IDENT=os.environ.get('R154_AIM','standing_aim_0');TRIAL=os.environ.get('R154_TRIAL','F');row=json.loads((O/(IDENT+'_build_'+TRIAL+'.json')).read_bytes());src=R/row['source'];assert read.sha(src)==row['source_sha256'];bpy.ops.wm.open_mainfile(filepath=str(src));read.frame(691)
tack_reference=geo.world(bpy.data.objects['BR_R89_Display_BR_Tack'])[0]
source_materials={n:material(bpy.data.materials[n]) for n in row['original_material_fingerprints']}
assert all(json.loads(json.dumps(m))==row['original_material_fingerprints'][n] for n,m in source_materials.items()),'Recorded material payload differs from protected source'
dest=R/row['candidate'];assert read.sha(dest)==row['candidate_sha256'];bpy.ops.wm.open_mainfile(filepath=str(dest));read.frame(691)
assert all(preserve.mesh_digest(bpy.data.objects[n])==h for n,h in row['original_mesh_fingerprints'].items());assert all(host(bpy.data.objects[n])==h for n,h in row['original_host_fingerprints'].items());assert all(material(bpy.data.materials[n])==h for n,h in source_materials.items());a=preserve.actions();assert all(a.get(n)==h for n,h in row['original_action_fingerprints'].items())
for f,values in row['protected_samples'].items():
 read.frame(int(f));assert all(hashlib.sha256(geo.world(bpy.data.objects[n])[0].astype('<f4').tobytes()).hexdigest()==h for n,h in values.items())
contacts={name:[] for name in ('R154_Saddle_Supported_Lance','R154_sling','R154_cuffs','R154_cup','R154_saddle_tabs')};max_anchor_error=0.;rigidity=0.;basis=None;axes=[];support_gaps=[];floor_gaps=[]
if bpy.data.objects.get('R154_Cape_Saddle_Contact') is not None:contacts['R154_Cape_Saddle_Contact']=[]
new_pairs=[]
frames=sorted(set([691+i/2 for i in range(241)]+[f+.25 for f in (691,721,751,781,810)]+[f+.75 for f in (691,721,751,781,810)]));saddle_idx=json.loads((O/'saddle_inventory.json').read_bytes())['tack_components'][7]['vertices']
for j,f in enumerate(frames):
 read.frame(f);guide,_=geo.world(bpy.data.objects['R154_guide']);axis=guide[1]-guide[0];axis/=np.linalg.norm(axis);axes.append(axis)
 tp,tt=geo.world(bpy.data.objects['BR_R89_Display_BR_Tack']);rot,off,_=body_frame.fit(tack_reference,tp);expected=rot@np.array(row['saddle_reference_anchor'])+off;max_anchor_error=max(max_anchor_error,float(np.linalg.norm(expected-guide[0])))
 q,t=geo.world(bpy.data.objects['R154_Saddle_Supported_Lance']);dist=np.linalg.norm(q[:,None]-q[None,:],axis=2)
 if basis is None:basis=dist
 rigidity=max(rigidity,float(np.max(abs(dist-basis))))
 newparts={}
 for n in contacts:
  p,u=geo.world(bpy.data.objects[n]);newparts[n]=(p,BVHTree.FromPolygons(p,u,all_triangles=True),p.min(0),p.max(0))
 hit_at={n:[] for n in contacts}
 for n in row['visible_original']:
  ob=bpy.data.objects[n]
  if ob.hide_render or not ob.visible_camera:continue
  p,t=geo.world(ob);lo=p.min(0);hi=p.max(0)
  candidates=[(name,item) for name,item in newparts.items() if not(np.any(item[3]<lo) or np.any(item[2]>hi))]
  if not candidates:continue
  tree=BVHTree.FromPolygons(p,t,all_triangles=True)
  for name,item in candidates:
   pairs=item[1].overlap(tree)
   if pairs:hit_at[name].append({'name':n,'triangle_pairs':len(pairs)})
  if n=='BR_R89_Loop_Fitted_Cloth':
   # Actual 1.75..2.1m bearing zone, not an arbitrary nearest hand-bone point.
   bearing=guide[0]+axis*((2.02-guide[0,2])/axis[2]);near,normal,k,gap=tree.find_nearest(Vector(bearing));support_gaps.append(float(gap))
 for name,hits in hit_at.items():
  if hits:contacts[name].append({'frame':f,'hits':hits})
 if 'R154_Cape_Saddle_Contact' in newparts:
  cape=newparts['R154_Cape_Saddle_Contact']
  pair_hits=[]
  for name,part in newparts.items():
   if name=='R154_Cape_Saddle_Contact':continue
   pairs=cape[1].overlap(part[1])
   if pairs:pair_hits.append({'part':name,'triangle_pairs':len(pairs)})
  if pair_hits:new_pairs.append({'frame':f,'hits':pair_hits})
  bearing=guide[0]+axis*((2.02-guide[0,2])/axis[2]);support_gaps.append(float(cape[1].find_nearest(Vector(bearing))[3]))
 mask=np.all(np.isin(tt,saddle_idx),axis=1);saddle_tree=BVHTree.FromPolygons(tp,tt[mask],all_triangles=True);cp=newparts['R154_cup'][0][:24];floor_gaps.append(min(float(saddle_tree.find_nearest(Vector(p))[3]) for p in cp))
 if (j+1)%30==0:print('## AUDIT',IDENT,j+1,{n:len(v) for n,v in contacts.items()},flush=True)
report={'source_sha256':row['candidate_sha256'],'sample_count':len(frames),'original_preservation':True,'original_meshes':len(row['original_mesh_fingerprints']),'original_materials':len(row['original_material_fingerprints']),'original_actions':len(row['original_action_fingerprints']),'evaluated_pose_checks':len(row['protected_samples']),'contacts':contacts,'new_cape_gear_contacts':new_pairs,'original_cape_visibility_replaced':row.get('visibility_replaced',[]),'max_saddle_anchor_error_m':max_anchor_error,'cup_floor_surface_gap_range_m':[min(floor_gaps),max(floor_gaps)],'rigidity_error_m':rigidity,'shoulder_bearing_gap_range_m':[min(support_gaps),max(support_gaps)],'largest_half_frame_axis_step_deg':float(np.degrees(np.arccos(np.clip(np.sum(np.array(axes[1:])*np.array(axes[:-1]),axis=1),-1,1))).max()),'contact_pass':not any(contacts.values()) and not new_pairs,'secured_mount_numeric_pass':max_anchor_error<.0005 and rigidity<.00001,'author_review':'pending','installed':False,'limits':'Exact matched stationary clocks only. Original cape data/poses preserved; displayed cape intentionally replaced by native contact copy. Contact intersections remain listed, including intended saddle ties; no silent exemption or author acceptance. Not a free coupled physical pole simulation. All other aims/independent gait clocks/variants/layers/export/runtime/game QA remain open.'}
(O/(IDENT+'_saved_audit_'+TRIAL+'.json')).write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8');print('## AUDIT COMPLETE',IDENT,report['secured_mount_numeric_pass'],'strict contacts',report['contact_pass'],flush=True)
