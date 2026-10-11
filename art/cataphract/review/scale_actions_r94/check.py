from pathlib import Path
import bpy,json,sys,math,numpy as np
from mathutils import Matrix,Vector
H=Path(__file__).resolve().parent;R=H.parents[3];W=H/'_work';A=sys.argv[-1];death=A in ['death','arrow']
sys.path[:0]=[str(R/'art/tools'),str(R/'art/cataphract/candidates/rear_trim_r7'),str(R/'art/cataphract/candidates/right_arm_guard_r1')]
import gear_kit as gk,common as c,controls,guard
rec=json.loads((H/(A+'_scene_receipt.json')).read_text());p=R/rec['scene'];assert c.sha(p)==rec['scene_sha256'];bpy.ops.wm.open_mainfile(filepath=str(p));s=bpy.context.scene;start,end=rec['frames'];tag='R94_'+A+'_';expected=np.load(W/(A+'_candidate_expected.npz'));source=np.load(W/(A+'_source_motion.npz'))
assert all(c.mesh_hash(bpy.data.objects[n])==v for n,v in rec['all_saved_mesh_hashes'].items())
rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];horse=bpy.data.objects['AnimalArmature'];cape=bpy.data.objects[tag+'Cataphract_Native_Cloth_Cloak_R1'];plume=bpy.data.objects['Cataphract_Plume'];weapon=bpy.data.objects['Cataphract_Lance' if A!='mace' else 'Cataphract_Mace'];torso=bpy.data.objects[tag+'Cataphract_R83_Full_Original_Torso'];carrier=bpy.data.objects['Cataphract_Shield'];setup=json.loads(rig['cataphract_arm_guard_setup'])
relative=Matrix(json.loads((H.parent/'scale_movement_r92/shield_mount_reference.json').read_text())['forearm_relative'])
def raw(ob):
 mods=[(m,m.show_viewport,m.show_render) for m in ob.modifiers]
 for m,_,_ in mods:m.show_viewport=m.show_render=False
 bpy.context.view_layer.update();q=gk.world_mesh(ob)[0]
 for m,v,r in mods:m.show_viewport=v;m.show_render=r
 return q
visible=[o for o in s.objects if o.type=='MESH' and not o.hide_render and not o.hide_get() and o.name!='Ground'];directions={'quarter':(-.65,1,-.3),'side':(-1,0,-.18),'opposite':(.7,-.7,-.32)};matrices={n:np.array(Vector(d).normalized().to_track_quat('-Z','Y').to_matrix()) for n,d in directions.items()};bounds={n:[np.full(3,np.inf),np.full(3,-np.inf)] for n in directions};errs={'cape':0,'plume':0,'horse':0,'weapon':0,'shield':0,'free_cape':0};checks=[];native_flags=[]
for f in range(start,end+1):
 i=f-start;s.frame_set(f);bpy.context.view_layer.update();controls.validate(rig,setup);faults=guard.inspect(rig)['failures'] if not death else []
 if faults:native_flags.append({'frame':f,'source_profile_flags':faults})
 a=raw(cape);errs['cape']=max(errs['cape'],float(np.max(np.abs(a-expected['cape'][i]))));errs['free_cape']=max(errs['free_cape'],float(np.max(np.abs(a[30:]-source['cape'][i,30:]))));errs['plume']=max(errs['plume'],float(np.max(np.abs(gk.world_mesh(plume)[0]-expected['plume'][i]))));errs['horse']=max(errs['horse'],float(np.max(np.abs(np.array([np.array(horse.matrix_world@b.matrix) for b in horse.pose.bones])-expected['horse'][i]))));errs['weapon']=max(errs['weapon'],float(np.max(np.abs(np.array(weapon.matrix_world)-expected['weapon'][i]))));shield_expected=expected['shield'][i] if death else np.array(rig.matrix_world@rig.pose.bones['lowerarm_l'].matrix@relative);errs['shield']=max(errs['shield'],float(np.max(np.abs(np.array(carrier.matrix_world)-shield_expected))))
 if (f-start)%2==0:
  tree=gk.FrameTrees();targets=[torso, bpy.data.objects[tag+'Cataphract_Helmet'],cape,*[bpy.data.objects[n] for n in rec['horse_targets']]];contacts={o.name:tree.overlap(weapon,o) for o in targets};old_contacts={n:tree.overlap(weapon,bpy.data.objects[n]) for n in ['Cataphract_Varangian_Torso_R1','Cataphract_Helmet','Cataphract_Native_Cloth_Cloak_R1']};capec={n:tree.overlap(cape,bpy.data.objects[n]) for n in rec['horse_targets']};oldcapec={n:tree.overlap(bpy.data.objects['Cataphract_Native_Cloth_Cloak_R1'],bpy.data.objects[n]) for n in rec['horse_targets']}
  shield_parts=[o for o in visible if o.name.startswith(('Cataphract_Round_flower_border_', 'R72_10_', 'R79_10_'))];assert shield_parts,'Missing actual equipped shield surfaces';shield_contacts={o.name+' vs '+q.name:tree.overlap(o,q) for o in shield_parts for q in [torso,bpy.data.objects[tag+'Cataphract_Helmet'],cape]};checks.append({'frame':f,'shield_contacts':shield_contacts,'weapon_contacts':contacts,'original_weapon_contacts':old_contacts,'cape_armor_contacts':capec,'original_cape_armor_contacts':oldcapec})
  world=np.concatenate([gk.world_mesh(o)[0] for o in visible]);assert np.isfinite(world).all()
  for n,m in matrices.items():q=world@m;bounds[n][0]=np.minimum(bounds[n][0],q.min(0));bounds[n][1]=np.maximum(bounds[n][1],q.max(0))
 if (f-start)%32==0:print('## R94',A,'reopened phase',f,flush=True)
assert max(errs.values())<3e-6,errs
cameras={n:{'target':(matrices[n]@((a+b)/2)).tolist(),'direction':directions[n],'ortho':float(max(b[0]-a[0],b[1]-a[1])*1.13)} for n,(a,b) in bounds.items()}
report={'status':'PASS sampled fidelity; contacts/guard observations separate','action':A,'scene_sha256':rec['scene_sha256'],'integer_samples':end-start+1,'native_control_samples':end-start+1,'rest_envelope_scope':('NOT_APPLICABLE: standing rest helper uses world-Z chest crop and cannot identify a horizontal fallen chest; no containment pass claimed' if death else 'Standing action observation; raised-elbow rest-style flags recorded'),'contact_samples':len(checks),'max_fidelity_error':errs,'native_source_flags':native_flags,'contacts':checks,'framing':cameras,'limits':'Native profile is source-specific. Finite surface intersections do not certify containment or continuous clearance. Complete visual review required. Original death arm/drop preserved.'};(H/(A+'_checks.json')).write_text(json.dumps(report,indent=2)+'\n');print('## R94',A,'fidelity PASS; body weapon pairs',max(x['weapon_contacts'][torso.name] for x in checks),flush=True)
