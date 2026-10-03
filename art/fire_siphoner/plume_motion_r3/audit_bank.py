"""Fresh playback geometry and exact fingerprints of all protected source data."""
import bpy,sys,json,hashlib,math
from pathlib import Path
import numpy as np
from mathutils.bvhtree import BVHTree
HERE=Path(__file__).resolve().parent;OLD=HERE.parent/'transition_cloth_r1';sys.path[:0]=[str(HERE),str(OLD)]
from motion_common import ac,b1,gk
import plume_common as pc,preserve
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest();r=json.loads((HERE/'final_receipt.json').read_text());c=json.loads((HERE/'cloth_receipt.json').read_text())
assert sha(bpy.data.filepath)==r['candidate_sha256'] and sha(r['source'])==r['source_sha256']
preserved=preserve.check(json.loads((HERE/'protected_motion_source.json').read_text()));rig=bpy.data.objects[b1.RIG];prop=bpy.data.objects['Sol_Hand_Siphon'];obj=bpy.data.objects[pc.PLUME];rows={};contacts={}
old_cloth=json.loads((OLD/'cloth_receipt.json').read_text());contact_labels={'inspection','walk','run','vertical','diagonal'}
assert not any(mod.type=='CLOTH' for o in bpy.data.objects for mod in o.modifiers)
for label,pair in r['pairs'].items():
 ac.play(rig,bpy.data.actions[pair['body']]);ac.play(prop,bpy.data.actions[pair['prop']]);ac.play(obj.data.shape_keys,bpy.data.actions[pair['plume']]);array=np.load(c['clips'][label]['file'])['display'];errors=[]
 contact_samples=[];old_array=np.load(old_cloth['clips'][label]['file'])['display'] if label in contact_labels else None
 for u in np.linspace(0,1,9):
  t=1.+u*(pair['range'][1]-1);bpy.context.scene.frame_set(math.floor(t),subframe=t%1);index=u*(len(array)-1) if pair['range'][1]>1 else 0.;lo=int(index);hi=min(lo+1,len(array)-1);expected=array[lo]*(1-(index-lo))+array[hi]*(index-lo)
  error=float(np.linalg.norm((pc.evaluated(obj)-expected)*70,axis=1).max()*1000);assert error<.01,(label,t,error);errors.append(error)
  if old_array is not None:
   vertices,triangles=gk.world_mesh(obj);full=set(c['clips'][label]['root_vertices']);selected=[tri.tolist() for tri in triangles if not any(int(i) in full for i in tri)];assert selected
   helmet=gk.world_bvh(bpy.data.objects['IB_Helmet10_shell']);after=len(BVHTree.FromPolygons(vertices.tolist(),selected,all_triangles=True).overlap(helmet))
   index=u*(len(old_array)-1);lo=int(index);hi=min(lo+1,len(old_array)-1);co=old_array[lo]*(1-(index-lo))+old_array[hi]*(index-lo)
   matrix=np.array(obj.matrix_world);vertices=co@matrix[:3,:3].T+matrix[:3,3];before=len(BVHTree.FromPolygons(vertices.tolist(),selected,all_triangles=True).overlap(helmet))
   contact_samples.append({'u':float(u),'before_triangle_pairs':before,'after_triangle_pairs':after})
 rows[label]={'samples':9,'max_saved_geometry_error_mm':max(errors),'display_span_helmet_local_mm':float(np.linalg.norm(np.ptp(array,axis=0)*70,axis=1).max()*1000)}
 if contact_samples:contacts[label]=contact_samples
 print('FRESH R3 BANK',label,rows[label],flush=True)
out={'candidate_sha256':r['candidate_sha256'],'preserved':preserved,'source_sha256_verified':True,'clips':rows,'helmet_contacts':contacts,'complete':True,'author_review':'Pending','coverage':'All 27 living banks at nine saved-file samples each; every original motion-source mesh/action/material/image/bind fingerprint unchanged. Detailed hair/helmet triangle overlaps compared at nine samples of inspection, gaits and both bashes, with the narrow sewn-root region excluded. The wider fixed crest already has embedded contacts. This does not certify zero intersections or continuous contact freedom.','death_scenes':'Original approved separate scenes unchanged','installed':False}
(HERE/'fresh_bank_checks.json').write_text(json.dumps(out,indent=2));print('FULL R3 SAVED PLAYBACK VERIFIED',flush=True)
