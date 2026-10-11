from pathlib import Path
import bpy,json,sys,math,numpy as np
from mathutils import Matrix,Vector
H=Path(__file__).resolve().parent;R=H.parents[3];W=H/'_work'
sys.path[:0]=[str(R/'art/tools'),str(R/'art/hoplite/sprites'),str(R/'art/cataphract/candidates/rear_trim_r7'),str(R/'art/cataphract/candidates/right_arm_guard_r1')]
import gear_kit as gk,common as c,render_sprites as rs,controls,guard
rec=json.loads((H/'scene_receipt.json').read_text());p=R/rec['scene'];assert c.sha(p)==rec['scene_sha256'];bpy.ops.wm.open_mainfile(filepath=str(p));s=bpy.context.scene;s.frame_set(0);bpy.context.view_layer.update()
assert all(c.mesh_hash(bpy.data.objects[n])==v for n,v in rec['all_saved_mesh_hashes'].items());expected=np.load(W/'candidate_expected.npz');source=np.load(W/'source_motion.npz')
rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];horse=bpy.data.objects['AnimalArmature'];cape=bpy.data.objects['R93_Cataphract_Native_Cloth_Cloak_R1'];plume=bpy.data.objects['Cataphract_Plume'];lance=bpy.data.objects['Cataphract_Lance'];socket=bpy.data.objects['Cataphract_Right_Palm_Socket_R1'];torso=bpy.data.objects['R93_Cataphract_R83_Full_Original_Torso'];carrier=bpy.data.objects['Cataphract_Shield']
relative=Matrix(json.loads((H.parent/'scale_movement_r92/shield_mount_reference.json').read_text())['forearm_relative']);href=Vector(json.loads((H.parent/'shield_elbow_r81/baseline_and_reference.json').read_text())['reference']['hinge_upper_local']);setup=json.loads(rig['cataphract_arm_guard_setup'])
def raw(ob):
 mods=[(m,m.show_viewport,m.show_render) for m in ob.modifiers]
 for m,_,_ in mods:m.show_viewport=m.show_render=False
 bpy.context.view_layer.update();q=gk.world_mesh(ob)[0]
 for m,v,r in mods:m.show_viewport=v;m.show_render=r
 return q
cfg=json.loads((R/'art/hoplite/sprites/sprite_config.json').read_text());rs.setup_render(cfg,24);rs.setup_lights(cfg,cfg['lighting']['preset']);s.render.threads=2
prefs=bpy.context.preferences.addons['cycles'].preferences;prefs.compute_device_type='OPTIX';prefs.get_devices();gpu=[d for d in prefs.devices if d.type=='OPTIX'];assert gpu
for d in prefs.devices:d.use=d in gpu
s.cycles.device='GPU'
visible=[o for o in s.objects if o.type=='MESH' and not o.hide_render and not o.hide_get() and o.name!='Ground'];directions={'quarter':(-.65,1,-.3),'side':(-1,0,-.18),'rear':(-.7,-.7,-.32)};matrices={n:np.array(Vector(d).normalized().to_track_quat('-Z','Y').to_matrix()) for n,d in directions.items()};bounds={n:[np.full(3,np.inf),np.full(3,-np.inf)] for n in directions}
checks=[];errs={'cape':0,'plume':0,'horse':0,'lance':0,'shield':0,'socket':0};protected_free_error=0
for f in range(101):
 s.frame_set(f);bpy.context.view_layer.update();controls.validate(rig,setup);faults=[v for v in guard.inspect(rig)['failures'] if v!='rest elbow too high'];assert not faults,(f,faults)
 a=raw(cape);errs['cape']=max(errs['cape'],float(np.max(np.abs(a-expected['cape'][f]))));errs['plume']=max(errs['plume'],float(np.max(np.abs(gk.world_mesh(plume)[0]-expected['plume'][f]))));errs['horse']=max(errs['horse'],float(np.max(np.abs(np.array([np.array(horse.matrix_world@b.matrix) for b in horse.pose.bones])-expected['horse'][f]))));errs['lance']=max(errs['lance'],float(np.max(np.abs(np.array(lance.matrix_world)-expected['lance'][f]))));errs['shield']=max(errs['shield'],float(np.max(np.abs(np.array(carrier.matrix_world)-np.array(rig.matrix_world@rig.pose.bones['lowerarm_l'].matrix@relative)))));errs['socket']=max(errs['socket'],float(np.max(np.abs(np.array(socket.matrix_world)-np.array(rig.matrix_world@rig.pose.bones['hand_r'].matrix)))))
 protected_free_error=max(protected_free_error,float(np.max(np.abs(a[30:]-source['cape'][f,30:]))))
 if f%2==0:
  tree=gk.FrameTrees();pb=rig.pose.bones;u=(pb['lowerarm_l'].head-pb['upperarm_l'].head).normalized();v=(pb['hand_l'].head-pb['lowerarm_l'].head).normalized();hinge=u.cross(v).normalized().dot((pb['upperarm_l'].matrix.to_3x3()@href).normalized());assert hinge>.99
  capec={n:tree.overlap(cape,bpy.data.objects[n]) for n in [torso.name,'Cataphract_R6_Front_Quarter_Armor','Cataphract_R7_Hind_Quarter_Armor','Cataphract_R13_Upper_Tail_Lamellar_Closure']};lancec={n:tree.overlap(lance,bpy.data.objects[n]) for n in [torso.name,'R93_Cataphract_Helmet','Cataphract_R6_Front_Quarter_Armor','Cataphract_R7_Hind_Quarter_Armor',cape.name,'Cataphract_Round_flower_border_board_R40']}
  inherited=tree.overlap(bpy.data.objects['Cataphract_Native_Cloth_Cloak_R1'],bpy.data.objects['Cataphract_R13_Upper_Tail_Lamellar_Closure']);assert capec['Cataphract_R13_Upper_Tail_Lamellar_Closure']==inherited,'New tail contacts beyond original source'
  checks.append({'frame':f,'cape_contacts':capec,'inherited_source_tail_contacts':inherited,'lance_contacts':lancec,'shield_hinge':hinge,'shield_flex_deg':math.degrees(u.angle(v))})
  world=np.concatenate([gk.world_mesh(o)[0] for o in visible]);assert np.isfinite(world).all()
  for n,m in matrices.items():q=world@m;bounds[n][0]=np.minimum(bounds[n][0],q.min(0));bounds[n][1]=np.maximum(bounds[n][1],q.max(0))
 if f%20==0:print('## R93 reopen/contact phase',f,flush=True)
assert max(errs.values())<3e-6,errs
report={'status':'PASS sampled fidelity and source guards; contact observations separate','scene_sha256':rec['scene_sha256'],'fidelity_integer_samples':101,'contact_samples':51,'max_fidelity_error':errs,'free_cape_source_error_m':protected_free_error,'contacts':checks,'limits':'Finite triangle intersections do not establish containment/continuous clearance/general anatomy; source guards certify native controls only. Original shield handle offset remains.'}
(H/'checks.json').write_text(json.dumps(report,indent=2)+'\n');assert not any(any(x['lance_contacts'].values()) for x in checks),'New lance/equipment crossings; preserve this report before correction'
cameras={n:{'target':(matrices[n]@((a+b)/2)).tolist(),'direction':directions[n],'ortho':float(max(b[0]-a[0],b[1]-a[1])*1.13)} for n,(a,b) in bounds.items()};cam=gk.ensure_camera('R93 Fixed Lance Review');outputs=[]
for finish,views in [('steel',['quarter','side','rear']),('gold',['quarter'])]:
 if finish=='gold':
  for ob in s.objects:
   if 'R93_gilded_slots' in ob:
    for slot,name in zip(ob.material_slots,json.loads(ob['R93_gilded_slots'])):slot.material=bpy.data.materials[name]
 for view in views:
  v=cameras[view];gk.aim_camera(cam,v['target'],v['direction'],v['ortho'])
  for f in range(0,100,2):
   s.frame_set(f);bpy.context.view_layer.update();dest=W/'renders'/(finish+'_'+view)/f'p{f:03d}.png';gk.render_png(cam,dest,(480,480));outputs.append({'path':dest.relative_to(R).as_posix(),'sha256':c.sha(dest)})
   if f%20==0:print('## R93 rendered',finish,view,f,flush=True)
  print('## R93 view complete',finish,view,flush=True)
(H/'render_receipt.json').write_text(json.dumps({'scene_sha256':rec['scene_sha256'],'framing':cameras,'frames':outputs,'method':'Native Cycles OptiX24samples, original Hoplite production lighting;50phases20fps/2.5s per complete action.'},indent=2)+'\n')
