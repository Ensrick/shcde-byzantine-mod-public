"""Reopen saved source; no simulation cache is relied on for final playback."""
import os,sys,json,hashlib
from pathlib import Path
import bpy,numpy as np
from mathutils.bvhtree import BVHTree
O=Path(__file__).resolve().parent;R=O.parents[3]
sys.path[:0]=[str(R/'art/border_rider/review/stowed_lance_r144'),str(R/'art/border_rider/review/equipment_idle_r136'),str(R/'art/border_rider/review/right_shoulder_carry_r150')]
import inspect_fitting as read,geometry_reader as geo,propagate as preserve
from preservation_contract_g import material,host
ident=os.environ.get('R153_AIM','standing_aim_0');row=json.loads((O/(ident+'_build_D.json')).read_bytes());src=R/row['source'];assert read.sha(src)==row['source_sha256'];bpy.ops.wm.open_mainfile(filepath=str(src));read.frame(691)
hosts={n:host(bpy.data.objects[n]) for n in row['original_mesh_fingerprints']};mats={n:material(m) for n,m in bpy.data.materials.items()};old_visible={}
for f in range(691,812,10):
 read.frame(f)
 for o in bpy.context.scene.objects:
  if o.type=='MESH' and not o.hide_render and o.visible_camera:old_visible[o.name]=True
dest=R/row['candidate'];assert read.sha(dest)==row['candidate_sha256'];bpy.ops.wm.open_mainfile(filepath=str(dest));read.frame(691)
assert all(host(bpy.data.objects[n])==h for n,h in hosts.items());assert all(material(bpy.data.materials[n])==m for n,m in mats.items());assert all(preserve.mesh_digest(bpy.data.objects[n])==h for n,h in row['original_mesh_fingerprints'].items());acts=preserve.actions();assert all(acts.get(n)==h for n,h in row['original_action_fingerprints'].items())
for f,values in row['protected_samples'].items():
 read.frame(int(f));assert all(hashlib.sha256(geo.world(bpy.data.objects[n])[0].astype('<f4').tobytes()).hexdigest()==h for n,h in values.items())
pole=bpy.data.objects['R153_Gravity_Supported_Lance'];band=bpy.data.objects['R153_Gravity_Draped_Leather_Sling'];guide=bpy.data.objects['R153_Physical_Rigid_Lance_Guide'];count=0;failures=[];sling_hits=[];rigidity=0;basis=None;tip=[];heel=[];axes=[];latch_error=0;gap=0
frames=sorted(set([691+i/2 for i in range(241)]+[f+.25 for f in (691,721,751,781,810)]+[f+.75 for f in (691,721,751,781,810)]))
for f in frames:
 read.frame(f);p,t=geo.world(pole);sp,st=geo.world(band);g,_=geo.world(guide);a=g[1]-g[0];a/=np.linalg.norm(a);dist=np.linalg.norm(p[:,None]-p[None,:],axis=2)
 if basis is None:basis=dist;first=sp.copy();firstpole=p.copy()
 rigidity=max(rigidity,float(np.max(abs(dist-basis))));tip.append(float(p[:,2].max()));heel.append(g[0].tolist());axes.append(a)
 pole_tree=BVHTree.FromPolygons(p,t,all_triangles=True);band_tree=BVHTree.FromPolygons(sp,st,all_triangles=True);hits=[];bhits=[]
 for n in old_visible:
  ob=bpy.data.objects[n]
  if ob.hide_render or not ob.visible_camera:continue
  q,u=geo.world(ob)
  if not len(u):continue
  tree=BVHTree.FromPolygons(q,u,all_triangles=True)
  if pole_tree.overlap(tree):hits.append(n)
  if band_tree.overlap(tree):bhits.append(n)
 if hits:failures.append({'frame':f,'objects':hits})
 if bhits:sling_hits.append({'frame':f,'objects':bhits})
 count+=1
 if count%60==0:print('## AUDIT',ident,count,'pole',len(failures),'band',len(sling_hits),flush=True)
result={'source_sha256':row['candidate_sha256'],'sample_count':count,'actor_meshes':len(hosts),'original_materials':len(mats),'original_action_curves':len(acts),'exact_actor_pose_checks':len(row['protected_samples']),'original_preservation':True,'pole_intersection_samples':failures,'sling_intersection_samples':sling_hits,'rigidity_error_m':rigidity,'tip_height_range_m':[min(tip),max(tip)],'heel_x_range_m':[min(x[0] for x in heel),max(x[0] for x in heel)],'heel_z_range_m':[min(x[2] for x in heel),max(x[2] for x in heel)],'largest_axis_step_deg':float(np.degrees(np.arccos(np.clip(np.sum(np.array(axes[1:])*np.array(axes[:-1]),axis=1),-1,1))).max()),'frozen_sling_loop_gap_m':float(np.linalg.norm(sp-first,axis=1).max()),'native_last_to_first_seam_m':row['loop_native_seam_m'],'pass':not failures and not sling_hits and rigidity<1e-5,'limits':'Matched stationary clip clock; guide uses damped contact projection, not a free coupled physical pole. Other aims/riding clocks/export/install/live QA not checked. No author acceptance.'}
(O/(ident+'_saved_audit_D.json')).write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8');print('## AUDIT COMPLETE',ident,result['pass'],flush=True)
