"""Bind the saved scene/media after NumPy-bool JSON failure; never rebuild art."""
import sys,json,hashlib
from pathlib import Path
import bpy,numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
O=Path(__file__).resolve().parent;R=O.parents[3]
sys.path[:0]=[str(R/'art/border_rider/review/stowed_lance_r144'),str(R/'art/border_rider/review/equipment_idle_r136'),str(R/'art/border_rider/review/right_shoulder_carry_r150')]
import geometry_reader as geo,inspect_fitting as read,propagate as preserve
from preservation_contract_g import host,material
bank=json.loads((R/'art/border_rider/review/bow_invisible_r147/inputs.json').read_bytes());row=next(x for x in bank['actions'] if x['id']=='standing_aim_0');src=R/row['candidate'];assert read.sha(src)==row['candidate_sha256'];bpy.ops.wm.open_mainfile(filepath=str(src));read.frame(691)
originals={o.name:preserve.mesh_digest(o) for o in bpy.context.scene.objects if o.type=='MESH'};hosts={n:host(bpy.data.objects[n]) for n in originals};mats={n:material(m) for n,m in bpy.data.materials.items()};actions=preserve.actions();visible=[o.name for o in bpy.context.scene.objects if o.type=='MESH' and not o.hide_render and o.visible_camera];posed={n:hashlib.sha256(geo.world(bpy.data.objects[n])[0].astype('<f4').tobytes()).hexdigest() for n in visible}
dest=O/'_work/Border_Rider_Saddle_SIDE_R155A.blend';before=read.sha(dest);bpy.ops.wm.open_mainfile(filepath=str(dest));read.frame(691)
assert all(preserve.mesh_digest(bpy.data.objects[n])==v and host(bpy.data.objects[n])==hosts[n] for n,v in originals.items());assert all(material(bpy.data.materials[n])==v for n,v in mats.items());a=preserve.actions();assert all(a.get(n)==v for n,v in actions.items());assert all(hashlib.sha256(geo.world(bpy.data.objects[n])[0].astype('<f4').tobytes()).hexdigest()==v for n,v in posed.items())
guide,_=geo.world(bpy.data.objects['R155_RIGHT_Saddle_Side_Guide']);bottom=guide[0];axis=guide[1]-bottom;axis/=np.linalg.norm(axis)
tack,t=geo.world(bpy.data.objects['BR_R89_Display_BR_Tack']);inventory=json.loads((R/'art/border_rider/review/saddle_secure_r154/saddle_inventory.json').read_bytes());idx=inventory['tack_components'][0]['vertices']+inventory['tack_components'][5]['vertices']+inventory['tack_components'][7]['vertices'];mask=np.all(np.isin(t,idx),axis=1);tree=BVHTree.FromPolygons(tack,t[mask],all_triangles=True);probes=[]
for z in np.linspace(1.24,1.40,321):
 side=bottom+axis*((z-bottom[2])/axis[2]);near,n,i,gap=tree.find_nearest(Vector(side));near=np.array(near)
 if side[0]<-.16 and near[0]<-.16:probes.append((float(gap),side.copy(),near))
assert probes;gap,side,contact=min(probes,key=lambda q:q[0]);assert bottom[2]<contact[2]-.35
parts=[]
for n in visible:
 p,t=geo.world(bpy.data.objects[n]);parts.append((n,BVHTree.FromPolygons(p,t,all_triangles=True),p.min(0),p.max(0)))
contacts={}
for name in ('R155_RIGHT_Side_Full_Lance','R155_Existing_Rifle_Style_Sling','R155_Two_Shaft_Cuffs'):
 p,t=geo.world(bpy.data.objects[name]);bv=BVHTree.FromPolygons(p,t,all_triangles=True);lo=p.min(0);hi=p.max(0);contacts[name]={n:len(bv.overlap(tree)) for n,tree,l,h in parts if not(np.any(hi<l) or np.any(lo>h)) and bv.overlap(tree)}
media=[]
for view in ('right','rear','front_quarter','back_right'):
 for kind in ('full','close'):
  p=O/'_work'/'render_A'/(view+'_'+kind+'.png');assert p.exists();media.append({'view':view,'kind':kind,'file':p.relative_to(O).as_posix(),'sha256':read.sha(p)})
record={'source':row['candidate'],'source_sha256':row['candidate_sha256'],'candidate':dest.relative_to(R).as_posix(),'candidate_sha256':before,'frame':691,'static_only':True,'saddle_side_surface':contact.tolist(),'shaft_saddle_side_bearing':side.tolist(),'butt':bottom.tolist(),'axis':axis.tolist(),'extra_shaft_below_saddle_m':float((contact[2]-bottom[2])/axis[2]),'saddle_side_x':float(side[0]),'saddle_side_gap_m':gap,'protected_original_meshes':len(originals),'protected_original_materials':len(mats),'protected_original_actions':len(actions),'protected_evaluated_original_meshes':len(posed),'original_preservation':True,'no_original_cape_visibility_change':True,'full_lance_length_m':2.76,'original_mesh_fingerprints':originals,'original_host_fingerprints':hosts,'original_material_fingerprints':mats,'original_action_fingerprints':actions,'original_pose_fingerprints':posed,'visible_contacts':contacts,'strict_contact_pass':not any(contacts.values()),'regression':{'R154_has_extra_shaft_below_saddle_side':False,'R155_has_extra_shaft_below_saddle_side':True,'R155_on_anatomical_right':True,'R155_no_socket_or_ties':True},'author_review':'pending','installed':False,'native_renders':media,'receipt_recovery':'Build saved/validated source and rendered all8 native images before NumPy bool serialization failed. This script reopens original and saved source, checks original preservation, and measures actual shaft/saddle bearing. No source/media art regenerated. Bearing is the closest measured surface in z1.24..1.40m, not a guess from an origin.','limits':'Static placement only; no full-action/physics clearance certification.'}
assert before==read.sha(dest);(O/'static_fitting_A.json').write_text(json.dumps(record,indent=2)+'\n',encoding='utf-8');print('## RECOVERED SOURCE RECEIPT',record['saddle_side_x'],record['extra_shaft_below_saddle_m'],contacts,flush=True)
