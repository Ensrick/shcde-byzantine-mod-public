"""Static measured RIGHT saddle-side shaft placement; no invented mounts."""
import json,sys,hashlib
from pathlib import Path
import bpy,numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
O=Path(__file__).resolve().parent;R=O.parents[3];P=R/'art/border_rider/review/shoulder_sling_r146'
sys.path[:0]=[str(P),str(R/'art/border_rider/review/stowed_lance_r144'),str(R/'art/border_rider/review/equipment_idle_r136'),str(R/'art/border_rider/review/right_shoulder_carry_r150'),str(R/'art/border_rider/review/body_sling_r152'),str(R/'art/hoplite/sprites'),str(R/'art/tools')]
import geometry_reader as geo,inspect_fitting as read,body_frame,rigid_lance,propagate as preserve,build_sling as shapes,body_sling_clean as seed
from preservation_contract_g import host,material
import render_sprites as rs,gear_kit as gk
O.joinpath('_work').mkdir(exist_ok=True)
bank=json.loads((R/'art/border_rider/review/bow_invisible_r147/inputs.json').read_bytes());row=next(x for x in bank['actions'] if x['id']=='standing_aim_0');src=R/row['candidate'];assert read.sha(src)==row['candidate_sha256'];bpy.ops.wm.open_mainfile(filepath=str(src));sc=bpy.context.scene;read.frame(691)
originals={o.name:preserve.mesh_digest(o) for o in sc.objects if o.type=='MESH'};hosts={n:host(bpy.data.objects[n]) for n in originals};mats={n:material(m) for n,m in bpy.data.materials.items()};actions=preserve.actions();visible=[o for o in sc.objects if o.type=='MESH' and not o.hide_render and o.visible_camera]
posed={o.name:hashlib.sha256(geo.world(o)[0].astype('<f4').tobytes()).hexdigest() for o in visible}
parts=[]
for ob in visible:
 p,t=geo.world(ob);parts.append((ob.name,BVHTree.FromPolygons(p,t,all_triangles=True),p.min(0),p.max(0)))
tack,tf=geo.world(bpy.data.objects['BR_R89_Display_BR_Tack']);inventory=json.loads((R/'art/border_rider/review/saddle_secure_r154/saddle_inventory.json').read_bytes());idx=inventory['tack_components'][0]['vertices']+inventory['tack_components'][5]['vertices']+inventory['tack_components'][7]['vertices'];mask=np.all(np.isin(tf,idx),axis=1);tree=BVHTree.FromPolygons(tack,tf[mask],all_triangles=True)
ref=np.load(P/'_work/body_reference.npz')['points'];rot,off,_=body_frame.fit(ref,geo.world(bpy.data.objects['BR_R89_Chest_Clasp'])[0]);cape=next(t for n,t,lo,hi in parts if n=='BR_R89_Loop_Fitted_Cloth')
# Verified right-back shoulder region from R151 is a preservation reference,
# not a claim that the previous correction establishes historical realism.
r151=json.loads((R/'art/border_rider/review/flank_anchor_r151/chosen.json').read_bytes())['records'][0]['contact_region'];support=np.array(r151['reference_point'])+np.array(r151['reference_normal'])*.028
raw=np.load(P/'_work/canonical_lance.npz');options=[]
for y in (-.04,0,.04,.08,.12):
 for z in (1.28,1.32,1.36):
  contact,n,face,d=tree.find_nearest(Vector((-.27,y,z)));contact=np.array(contact)
  if contact[0]>-.16:continue
  # The pole passes outside the RIGHT saddle side. Its butt is well below this
  # bearing; the saddle is not the lower endpoint and no socket is constructed.
  side=contact+np.array([-.021,0,0]);axis=support-side;axis/=np.linalg.norm(axis)
  if axis[2]<.94:continue
  bottom=side-axis*((side[2]-.88)/axis[2]);rm=np.array(Vector((0,0,1)).rotation_difference(Vector(axis)).to_matrix());p=raw['points']@rm.T+bottom;bv=BVHTree.FromPolygons(p,raw['triangles'],all_triangles=True);lo=p.min(0);hi=p.max(0)
  hits={n:len(bv.overlap(t)) for n,t,l,h in parts if not(np.any(hi<l) or np.any(lo>h))};hits={n:v for n,v in hits.items() if v}
  # Keep constraints transparent: original cape contacts are not excluded as a
  # pass. Choose the smallest complete visible-gear intersection count only
  # among right-side placements, then list the actual result for review.
  if bottom[2]>=contact[2]-.35:continue
  options.append((sum(hits.values()),abs(side[1]-.04),bottom,axis,contact,side,hits))
assert options,'No measured right saddle-side candidate'
_,_,bottom,axis,contact,side,hits=min(options,key=lambda q:q[:2]);assert bottom[2]<contact[2]-.35 and side[0]<-.16
def mesh(name,p,f,mat):
 me=bpy.data.meshes.new(name);me.from_pydata(np.asarray(p).tolist(),[],f);me.update()
 if mat:me.materials.append(mat)
 ob=bpy.data.objects.new(name,me);sc.collection.objects.link(ob);return ob
guide=mesh('R155_RIGHT_Saddle_Side_Guide',[bottom,bottom+axis],[],None);guide.hide_render=True;guide.visible_camera=False
lib=json.loads((R/'art/border_rider/review/stowed_lance_r144/fitting_manifest.json').read_bytes());library=R/lib['canonical_library'];assert read.sha(library)==lib['canonical_library_sha256']
with bpy.data.libraries.load(str(library),link=False) as(a,b):b.objects=['R144_Canonical_Lance']
pole=b.objects[0];sc.collection.objects.link(pole);pole.name='R155_RIGHT_Side_Full_Lance';pole.hide_render=False;pole.visible_camera=True;rigid_lance.attach(pole,guide,raw['points'])
seed.COLLAR_HEIGHTS=(1.44,1.965);p,f,c,cf,info=seed.fit(bottom,axis,rot,off,bpy.data.objects,geo.world,shapes);leather=bpy.data.objects['BR_Spear_Strap'].data.materials[0];band=mesh('R155_Existing_Rifle_Style_Sling',p,f,leather);cuffs=mesh('R155_Two_Shaft_Cuffs',c,cf,leather)
for ob in (band,cuffs):
 for poly in ob.data.polygons:poly.use_smooth=True
assert all(preserve.mesh_digest(bpy.data.objects[n])==h and host(bpy.data.objects[n])==hosts[n] for n,h in originals.items());assert all(material(bpy.data.materials[n])==v for n,v in mats.items());now=preserve.actions();assert all(now.get(n)==v for n,v in actions.items());assert all(hashlib.sha256(geo.world(bpy.data.objects[n])[0].astype('<f4').tobytes()).hexdigest()==v for n,v in posed.items())
assert not any(o.name.startswith(('R154_','R155_cup','R155_saddle_tab')) for o in sc.objects)
sc.frame_set(691);bpy.context.preferences.filepaths.save_version=0;dest=O/'_work/Border_Rider_Saddle_SIDE_R155A.blend';assert not dest.exists();bpy.ops.wm.save_as_mainfile(filepath=str(dest),compress=True)
q,t=geo.world(pole);contacts={}
for ob in (pole,band,cuffs):
 p,t=geo.world(ob);bv=BVHTree.FromPolygons(p,t,all_triangles=True);lo=p.min(0);hi=p.max(0);contacts[ob.name]={n:len(bv.overlap(tree)) for n,tree,l,h in parts if not(np.any(hi<l) or np.any(lo>h)) and bv.overlap(tree)}
old=json.loads((R/'art/border_rider/review/saddle_secure_r154/standing_aim_0_build_I.json').read_bytes())['motion'][0]['bottom']
record={'source':row['candidate'],'source_sha256':row['candidate_sha256'],'candidate':dest.relative_to(R).as_posix(),'candidate_sha256':read.sha(dest),'frame':691,'static_only':True,'saddle_side_surface':contact.tolist(),'shaft_saddle_side_bearing':side.tolist(),'butt':bottom.tolist(),'axis':axis.tolist(),'extra_shaft_below_saddle_m':float((contact[2]-bottom[2])/axis[2]),'saddle_side_x':float(side[0]),'saddle_side_gap_m':float(np.linalg.norm(side-contact)),'protected_original_meshes':len(originals),'protected_original_materials':len(mats),'protected_original_actions':len(actions),'protected_evaluated_original_meshes':len(posed),'original_preservation':True,'no_original_cape_visibility_change':True,'full_lance_length_m':2.76,'original_mesh_fingerprints':originals,'original_host_fingerprints':hosts,'original_material_fingerprints':mats,'original_action_fingerprints':actions,'original_pose_fingerprints':posed,'visible_contacts':contacts,'strict_contact_pass':not any(contacts.values()),'regression':{'R154_has_extra_shaft_below_saddle_side':old[2]<contact[2]-.35,'R155_has_extra_shaft_below_saddle_side':bottom[2]<contact[2]-.35,'R155_on_anatomical_right':side[0]<-.16,'R155_no_socket_or_ties':True},'author_review':'pending','installed':False,'limits':'Static placement proof only. No turn/shooting/riding/physics clearance certification; no anatomy or actor motion changes.'}
cfg=json.loads((R/'art/border_rider/review/saddle_secure_r154/render_config.json').read_bytes())['config'];rs.setup_render(cfg,16);rs.setup_lights(cfg,cfg['lighting']['preset']);prefs=bpy.context.preferences.addons['cycles'].preferences;prefs.compute_device_type='OPTIX';prefs.get_devices()
for d in prefs.devices:d.use=d.type=='OPTIX'
sc.cycles.device='GPU';sc.render.threads_mode='FIXED';sc.render.threads=2;cam=gk.ensure_camera('R155_Placement_Proof');media=[]
for view,look in {'right':(1,0,-.16),'rear':(0,-1,-.16),'front_quarter':(1,1,-.4),'back_right':(1,-1,-.35)}.items():
 for kind,scale,target,size in (('full',4.1,(0,-.15,1.82),(400,650)),('close',1.60,(-.10,-.02,1.64),(500,620))):
  gk.aim_camera(cam,Vector(target),Vector(look),scale);out=O/'_work'/'render_A'/(view+'_'+kind+'.png');out.parent.mkdir(parents=True,exist_ok=True);assert not out.exists();gk.render_png(cam,out,size);media.append({'view':view,'kind':kind,'file':out.relative_to(O).as_posix(),'sha256':read.sha(out)});print('## R155 PROOF',view,kind,flush=True)
record['native_renders']=media;(O/'static_fitting_A.json').write_text(json.dumps(record,indent=2,default=lambda value: value.item())+'\n',encoding='utf-8');print('## R155 STATIC SAVED',record['regression'],contacts,flush=True)
