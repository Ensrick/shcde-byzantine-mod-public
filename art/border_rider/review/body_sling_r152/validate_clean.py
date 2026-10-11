"""Fresh native reopening: actor preservation, fixed flank, rigid pole and sling."""
import sys,json,hashlib,math
from pathlib import Path
import bpy,numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
O=Path(__file__).resolve().parent;R=O.parents[3];P=R/'art/border_rider/review/shoulder_sling_r146'
sys.path[:0]=[str(O),str(R/'art/border_rider/review/flank_anchor_r151'),str(P),str(R/'art/border_rider/review/stowed_lance_r144'),str(R/'art/border_rider/review/equipment_idle_r136'),str(R/'art/border_rider/review/right_shoulder_carry_r150')]
import probe,inspect_fitting as read,geometry_reader as geo,body_frame,propagate as preserve,body_sling_clean as body_sling
from preservation_contract_g import material,host
def main():
 out=O/('saved_audit_'+ACTION+'_clean.json');assert not out.exists();bank=json.loads((O/'fitting_manifest_clean.json').read_bytes());results=[]
 for row in bank['sources']:
  if row['id']!=ACTION:continue
  src=R/row['source'];assert read.sha(src)==row['source_sha256'];bpy.ops.wm.open_mainfile(filepath=str(src));read.frame(691);hosts={n:host(bpy.data.objects[n]) for n in row['original_mesh_fingerprints']};mats={m.name:material(m) for m in bpy.data.materials};native={}
  for f in (691,706,721,736,751,766,781,796,811):
   read.frame(f);native[f]={n:hashlib.sha256(geo.world(bpy.data.objects[n])[0].astype('<f4').tobytes()).hexdigest() for n in hosts if not bpy.data.objects[n].hide_render and bpy.data.objects[n].visible_camera}
  path=R/row['candidate'];assert read.sha(path)==row['candidate_sha256'];bpy.ops.wm.open_mainfile(filepath=str(path));read.frame(691);assert all(host(bpy.data.objects[n])==v for n,v in hosts.items());assert all(material(bpy.data.materials[n])==v for n,v in mats.items());assert all(preserve.mesh_digest(bpy.data.objects[n])==v for n,v in row['original_mesh_fingerprints'].items());actions=preserve.actions();assert all(actions.get(n)==v for n,v in row['original_action_fingerprints'].items())
  for f,poses in native.items():
   read.frame(f);assert all(hashlib.sha256(geo.world(bpy.data.objects[n])[0].astype('<f4').tobytes()).hexdigest()==v for n,v in poses.items())
  read.frame(691);tack=bpy.data.objects['BR_R89_Display_BR_Tack'];tref,_=geo.world(tack);pole=bpy.data.objects[row['new_parts'][0]];sling=bpy.data.objects[row['new_parts'][2]];latches=bpy.data.objects[row['new_parts'][1]];active=[]
  for f in range(691,812,10):
   read.frame(f)
   for ob in bpy.context.scene.objects:
    if ob.type=='MESH' and not ob.hide_render and ob.visible_camera and ob.name not in row['new_parts'] and ob not in active:active.append(ob)
  errors=[];strap_hits=[];anchor_error=0.;max_contact=0.;max_height=0.;min_height=99.;rigidity=0.;reference=None;first=None;last=None;bottoms=[];tilts=[];latch_error=0.;wrap_gap=0.;horse_gap=0.;firststrap=None;laststrap=None
  for j in range(481):
   f=691+j/4;read.frame(f);p,t=geo.world(pole);guide,_=geo.world(bpy.data.objects[row['guide']]);axis=guide[1]-guide[0];axis/=np.linalg.norm(axis);bottom=guide[0];cur,_=geo.world(tack);rot,off,res=body_frame.fit(tref,cur);local=rot.T@(bottom-off);anchor_error=max(anchor_error,float(np.linalg.norm(local-np.array(row['lower_reference']))));bottoms.append(local.tolist());max_height=max(max_height,float(p[:,2].max()));min_height=min(min_height,float(p[:,2].min()));tilts.append(math.degrees(math.acos(np.clip(axis[2],-1,1))));parts=[]
   for ob in active:
    if ob.hide_render or not ob.visible_camera:continue
    other,tri=geo.world(ob)
    if len(tri):parts.append((ob.name,other.min(0),other.max(0),BVHTree.FromPolygons(other,tri,all_triangles=True)))
   hit=probe.collisions(p,t,parts)
   if hit:errors.append({'frame':f,'collisions':hit})
   sp,st=geo.world(sling);rp,rt=geo.world(latches);centers=sp.reshape(-1,6,3).mean(1)
   if firststrap is None:firststrap=sp.copy()
   laststrap=sp
   for endpoint,z in ((centers[0],body_sling.COLLAR_HEIGHTS[1]),(centers[-1],body_sling.COLLAR_HEIGHTS[0])):
    c=bottom+axis*((z-bottom[2])/axis[2]);d=endpoint-c;d-=axis*(d@axis);latch_error=max(latch_error,abs(float(np.linalg.norm(d))-.027))
   # Full ribbon vs all original visible geometry. No actor intersections are
   # excused as intended contact: collars contact only the separate new shaft.
   hit=probe.collisions(sp,st,parts)
   if hit:strap_hits.append({'frame':f,'collisions':hit})
   hp,ht=geo.world(bpy.data.objects['BR_R89_Display_Kenchoo_Body_CC0_Gaits_PROOF']);htree=BVHTree.FromPolygons(hp,ht,all_triangles=True);_,_,_,d=htree.find_nearest(Vector(bottom));horse_gap=max(horse_gap,d)
   bp,bt=geo.world(bpy.data.objects['BR_R89_Display_Warrior_Part_Upper']);cp,ct=geo.world(bpy.data.objects['BR_R89_Loop_Fitted_Cloth']);trees=[BVHTree.FromPolygons(bp,bt,all_triangles=True),BVHTree.FromPolygons(cp,ct,all_triangles=True)]
   if j%4==0:
    for c in centers[32:613]:wrap_gap=max(wrap_gap,min(tree.find_nearest(Vector(c))[3] for tree in trees))
   dist=np.linalg.norm(p[:,None]-p[None,:],axis=2)
   if reference is None:reference=dist;first=p.copy()
   rigidity=max(rigidity,float(np.max(np.abs(reference-dist))));last=p
   if j%120==0:print('## R152 FINAL AUDIT',row['id'],f,'pole hits',len(errors),'strap hits',len(strap_hits),flush=True)
  result={'id':row['id'],'candidate_sha256':row['candidate_sha256'],'samples':481,'lower_anchor':row['lower_reference'],'max_horse_frame_lower_error_m':anchor_error,'lower_x_range_m':[min(v[0] for v in bottoms),max(v[0] for v in bottoms)],'lower_z_range_m':[min(v[2] for v in bottoms),max(v[2] for v in bottoms)],'tilt_from_vertical_deg':[min(tilts),max(tilts)],'rest_tilt_deg':tilts[0],'max_butt_to_horse_surface_m':horse_gap,'max_wrap_surface_gap_m':wrap_gap,'max_latch_radial_error_m':latch_error,'max_height_m':max_height,'min_height_m':min_height,'max_rigidity_error_m':rigidity,'loop_gap_m':float(np.max(np.linalg.norm(last-first,axis=1))),'strap_loop_gap_m':float(np.max(np.linalg.norm(laststrap-firststrap,axis=1))),'original_meshes':len(hosts),'original_materials':len(mats),'original_actions':len(row['original_action_fingerprints']),'original_evaluated_body_poses':9,'failures':errors,'strap_intersections':strap_hits,'pass':not errors and not strap_hits and anchor_error<.001 and rigidity<.00001 and latch_error<.001};results.append(result);out.write_text(json.dumps({'schema':'r152-native-quarter-audit/2','records':results,'horse_clock_coverage':'Matched stationary sources only, not independent riding/upper clocks','author_review':'pending','installed':False},indent=2)+'\n');print('## R152 FINAL RESULT',row['id'],result['pass'],len(errors),len(strap_hits),flush=True)
 # An audit exit0 means measurements completed, not contact acceptance.
 # A false pass forbids promotion/installation and must be reported.
if __name__=='__main__':main()
