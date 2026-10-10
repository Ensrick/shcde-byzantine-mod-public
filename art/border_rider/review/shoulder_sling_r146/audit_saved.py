"""Reopen complete candidates, retain real crossings rather than hiding failures."""
import sys,json,hashlib
from pathlib import Path
import bpy,numpy as np
from mathutils.bvhtree import BVHTree
O=Path(__file__).resolve().parent;R=O.parents[3]
sys.path.insert(0,str(O))
import body_frame
sys.path[:0]=[str(R/'art/border_rider/review/stowed_lance_r144'),str(R/'art/border_rider/review/equipment_idle_r136')]
import inspect_fitting as read,geometry_reader as geo,propagate as preserve

def main():
 bank=json.loads((O/'fitting_manifest.json').read_bytes());cal=json.loads((O/'calibration.json').read_bytes());results=[]
 for row in bank['sources']:
  source=R/row['source'];candidate=R/row['candidate'];assert read.sha(source)==row['source_sha256'];assert read.sha(candidate)==row['candidate_sha256']
  bpy.ops.wm.open_mainfile(filepath=str(candidate));read.frame(691)
  protected=all(preserve.mesh_digest(bpy.data.objects[n])==v for n,v in row['original_mesh_fingerprints'].items())
  curves=preserve.actions();assert protected and all(curves.get(n)==v for n,v in row['original_action_fingerprints'].items())
  old=read.obj('BR_Spear');assert not old.visible_camera
  new=[bpy.data.objects[n] for n in row['new_parts']];lance=bpy.data.objects['R146_Shoulder_Lance']
  originalstrap=read.obj('BR_Spear_Strap');measured=row['option'].get('actual_chest',False);clasp=bpy.data.objects['BR_R89_Chest_Clasp'];clock=clasp.data.shape_keys if measured else originalstrap.data.shape_keys
  if measured:reference=np.load(O/'_work/body_reference.npz')['points'];assert not originalstrap.visible_camera
  driver_parts=[o for o in new if not(row.get('rigid_guide') and o==lance)]
  if row.get('rigid_guide'):
   guide=bpy.data.objects[row['rigid_guide']];assert guide.hide_render and not guide.visible_camera;assert lance.data.shape_keys is None
   assert lance.modifiers['R146_Rigid_Clock_Attachment'].node_group is not None;driver_parts.append(guide)
  for ob in driver_parts:
   assert ob.data.shape_keys and len(ob.data.shape_keys.key_blocks)==120
   assert ob.data.shape_keys.animation_data.drivers[0].driver.variables[0].targets[0].id==clock
  targets=[]
  for f in range(691,812,5):
   read.frame(f)
   for ob in bpy.context.scene.objects:
    if ob.type=='MESH' and not ob.hide_render and ob.visible_camera and ob not in new and ob not in targets:
     targets.append(ob)
  # Actual active original meshes, not just a hand-picked approximation.
  horse=read.obj('Kenchoo_Body_CC0_Gaits_PROOF');mode=row['id'].split('_')[0]
  cache=next(r for r in cal['sources'] if r['id']==mode+'_aim_0');data=np.load(O/('_work/'+cache['cache']));htri=data['Kenchoo_Body_CC0_Gaits_PROOF_triangles']
  phases=[]
  for i,pose in enumerate(cache['poses']):
   p=data['Kenchoo_Body_CC0_Gaits_PROOF_points_'+str(i)];phases.append((p.min(0),p.max(0),BVHTree.FromPolygons(p,htri,all_triangles=True)))
  failures=[];matched=0;crossed=0;rigidity=0.;attach=0.;tips=[];lance_axes=[];root_shape=None
  for step in range(241):
   f=691+step/2;read.frame(f);a,t=geo.world(lance);tree=BVHTree.FromPolygons(a,t,all_triangles=True)
   if root_shape is None:root_shape=np.linalg.norm(a[:,None]-a[None,:],axis=2)
   rigidity=max(rigidity,float(np.abs(np.linalg.norm(a[:,None]-a[None,:],axis=2)-root_shape).max()))
   for ob in targets:
    if ob.hide_render or not ob.visible_camera:continue
    p,pt=geo.world(ob)
    if np.any(a.max(0)<p.min(0)) or np.any(a.min(0)>p.max(0)):continue
    count=len(tree.overlap(BVHTree.FromPolygons(p,pt,all_triangles=True)))
    if count:failures.append({'frame':f,'part':ob.name,'pairs':count,'test':'lance_original_mesh'})
   original,_=geo.world(clasp if measured else originalstrap)
   if measured:rotation,offset,residual=body_frame.fit(reference,original)
   for name,indices in (('R146_Shoulder_Sling_Upper',slice(8,12)),('R146_Shoulder_Sling_Lower',slice(12,16))):
    expected=body_frame.captured_anchor(reference,original,row['body_anchor_roots']['Upper' if name.endswith('Upper') else 'Lower']) if measured else original[indices].mean(0)
    p,pt=geo.world(bpy.data.objects[name]);attach=max(attach,float(np.linalg.norm(p[:4].mean(0)-expected)))
   for ob in new:
    p,pt=geo.world(ob);lo=p.min(0);hi=p.max(0);st=BVHTree.FromPolygons(p,pt,all_triangles=True)
    for j,(hlo,hhi,htree) in enumerate(phases):
     crossed+=1
     if np.any(hi<hlo) or np.any(lo>hhi):continue
     count=len(st.overlap(htree))
     if count:failures.append({'frame':f,'horse_phase':cache['poses'][j]['frame'],'part':ob.name,'pairs':count,'test':'independent_horse'})
   _,_,basis=np.linalg.svd(a-a.mean(0),full_matrices=False);axis=basis[0];axis*=1 if axis[2]>0 else -1;proj=a@axis;tips.append(a[proj.argmax()].tolist());lance_axes.append(axis.tolist());matched+=1
  tips=np.array(tips);axes=np.array(lance_axes);angular=float(np.rad2deg(np.arccos(np.clip(axes@axes[0],-1,1))).max())
  record={'id':row['id'],'candidate_sha256':row['candidate_sha256'],'protected_original_meshes':len(row['original_mesh_fingerprints']),'protected_original_actions':len(row['original_action_fingerprints']),'all_original_data_unchanged':True,'sampled_complete_half_frames':matched,'active_original_meshes_checked':[o.name for o in targets],'independent_newgear_horse_pairings':crossed,'maximum_lance_distance_change_m':rigidity,'maximum_sling_root_gap_m':attach,'lance_tip_xyz_span_m':(tips.max(0)-tips.min(0)).tolist(),'lance_angular_span_deg':angular,'tip_loop_gap_m':float(np.linalg.norm(tips[0]-tips[-1])),'failures':failures,'visual_acceptance':'pending','limitations':'Half-frame finite samples and25 independently timed horse poses; no native sprite layer/variant/export/install proof. Strap/body contact is intended and not certified as cloth physics.'}
  results.append(record);(O/'saved_audit.json').write_text(json.dumps({'schema':'r146-saved-equipped-audit/1','sources':results,'author_review':'pending','installed':False},indent=2)+'\n',encoding='utf-8')
  print('## R146 AUDIT',row['id'],'half poses',matched,'horse pairings',crossed,'failures',len(failures),'rigidity m',rigidity,'root gap m',attach,flush=True)
  record['passed']=not failures and rigidity<(.00001 if row.get('rigid_guide') else .001) and attach<.00001 and record['tip_loop_gap_m']<.00001
  assert read.sha(source)==row['source_sha256'];assert read.sha(candidate)==row['candidate_sha256']
 (O/'saved_audit.json').write_text(json.dumps({'schema':'r146-saved-equipped-audit/1','sources':results,'author_review':'pending','installed':False},indent=2)+'\n',encoding='utf-8')
 assert all(r['passed'] for r in results),[(r['id'],r['failures'][:3],r['maximum_lance_distance_change_m']) for r in results if not r['passed']]
if __name__=='__main__':main()
