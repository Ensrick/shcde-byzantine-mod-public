from pathlib import Path
import bpy,json,sys,math,numpy as np
from mathutils import Vector
H=Path(__file__).resolve().parent;R=H.parents[3];W=H/'_work'
sys.path[:0]=[str(R/'art/tools'),str(R/'art/hoplite/sprites'),str(R/'art/cataphract/candidates/rear_trim_r7')]
import gear_kit as gk,render_sprites as rs,common as c
gait=sys.argv[-1];rec=json.loads((H/(gait+'_scene_receipt.json')).read_text());p=R/rec['scene'];assert c.sha(p)==rec['scene_sha256'];bpy.ops.wm.open_mainfile(filepath=str(p));s=bpy.context.scene;s.frame_set(0);bpy.context.view_layer.update()
assert all(c.mesh_hash(bpy.data.objects[n])==v for n,v in rec['all_saved_mesh_hashes'].items())
base=json.loads((H.parent/('movement_shields_r77' if gait=='walk' else 'canter_shields_r78')/'scene_receipt.json').read_text())
for v in base['variants']:
 if v['key']!='sentinel_round/flower_border':
  for n in v['all_objects']:bpy.data.objects.remove(bpy.data.objects[n],do_unlink=True)
cfg=json.loads((R/'art/hoplite/sprites/sprite_config.json').read_text());rs.setup_render(cfg,24);rs.setup_lights(cfg,cfg['lighting']['preset']);s.render.threads=2
prefs=bpy.context.preferences.addons['cycles'].preferences;prefs.compute_device_type='OPTIX';prefs.get_devices()
gpu=[d for d in prefs.devices if d.type=='OPTIX'];assert gpu,'Scoped GPU device unavailable'
for d in prefs.devices:d.use=d in gpu
s.cycles.device='GPU';print('## R92 scoped Cycles GPU',[(d.name,d.type) for d in gpu],flush=True)
visible=[o for o in s.objects if o.type=='MESH' and not o.hide_render and not o.hide_get() and o.name!='Ground']
directions={'quarter':(-.65,1,-.35),'side':(1,0,-.18),'rear':(-.7,-.7,-.32)}
matrices={n:np.array(Vector(d).normalized().to_track_quat('-Z','Y').to_matrix()) for n,d in directions.items()};bounds={n:[np.full(3,np.inf),np.full(3,-np.inf)] for n in directions}
contacts=[];geometry=[]
cape=bpy.data.objects['R92_Cataphract_Native_Cloth_Cloak_R1'];torso=bpy.data.objects['R92_Cataphract_R83_Full_Original_Torso'];rig=bpy.data.objects['Shared_Humanoid_CC0_Rig']
href=Vector(json.loads((H.parent/'shield_elbow_r81/baseline_and_reference.json').read_text())['reference']['hinge_upper_local'])
from mathutils import Matrix
shield_relative=Matrix(json.loads((H/'shield_mount_reference.json').read_text())['forearm_relative'])
for f in range(0,128,2):
 s.frame_set(f);bpy.context.view_layer.update();v=np.concatenate([gk.world_mesh(o)[0] for o in visible]);assert np.isfinite(v).all()
 for n,m in matrices.items():q=v@m;bounds[n][0]=np.minimum(bounds[n][0],q.min(0));bounds[n][1]=np.maximum(bounds[n][1],q.max(0))
 pb=rig.pose.bones;u=(pb['lowerarm_l'].head-pb['upperarm_l'].head).normalized();lo=(pb['hand_l'].head-pb['lowerarm_l'].head).normalized();a=u.cross(lo).normalized().dot((pb['upperarm_l'].matrix.to_3x3()@href).normalized());assert a>.99,'Shield elbow hinge reversed'
 assert np.max(np.abs(np.array(bpy.data.objects['Cataphract_Shield'].matrix_world)-np.array(rig.matrix_world@pb['lowerarm_l'].matrix@shield_relative)))<2e-6,'Shield detached from forearm'
 tree=gk.FrameTrees();contact={n:tree.overlap(cape,bpy.data.objects[n]) for n in [torso.name,'R50_Physics_Cataphract_R6_Front_Quarter_Armor','R50_Physics_Cataphract_R7_Hind_Quarter_Armor','Cataphract_R13_Upper_Tail_Lamellar_Closure','Cataphract_R6_Curved_Cantle']};contacts.append({'frame':f,'cape_contacts':contact,'shield_hinge_alignment':a,'shield_flex_deg':math.degrees(u.angle(lo))})
 for ob in [torso,bpy.data.objects['R92_Cataphract_R83_Full_Original_boots']]:
  a,t=gk.world_mesh(ob);geometry.append({'frame':f,'object':ob.name,'vertices':len(a),'triangles':len(t)})
 if f%32==0:print('## R92 saved motion checks',gait,f,flush=True)
cameras={n:{'target':(matrices[n]@((a+b)/2)).tolist(),'direction':directions[n],'ortho':float(max(b[0]-a[0],b[1]-a[1])*1.13)} for n,(a,b) in bounds.items()}
(H/(gait+'_checks.json')).write_text(json.dumps({'scene_sha256':rec['scene_sha256'],'reopened_mesh_hashes_pass':True,'samples':64,'geometry':geometry,'contact_reports':contacts,'limits':'Finite surface pairs, not containment or universal anatomy. Sewn shoulder fold can contact torso; examine rendered cloth. Source horse armor fractional contacts unchanged.'},indent=2)+'\n')
cam=gk.ensure_camera('R92 Fixed Movement Review');outputs=[]
for finish,views in [('steel',['quarter','side','rear']),('gold',['quarter'])]:
 if finish=='gold':
  for ob in s.objects:
   if 'R92_gilded_slots' in ob:
    for slot,name in zip(ob.material_slots,json.loads(ob['R92_gilded_slots'])):slot.material=bpy.data.materials[name]
 for view in views:
  v=cameras[view];gk.aim_camera(cam,v['target'],v['direction'],v['ortho'])
  for f in range(0,128,2):
   s.frame_set(f);bpy.context.view_layer.update();dest=W/'renders'/(gait+'_'+finish+'_'+view)/f'p{f:03d}.png';gk.render_png(cam,dest,(480,480));outputs.append({'path':dest.relative_to(R).as_posix(),'sha256':c.sha(dest)})
   if f%32==0:print('## R92 rendered',gait,finish,view,f,flush=True)
  print('## R92 view complete',gait,finish,view,flush=True)
 if finish=='gold' and gait=='walk':
  s.cycles.samples=64
  s.frame_set(0);bpy.context.view_layer.update();gk.aim_camera(cam,(0,-.67,1.5),(-.65,1,-.12),1.85);dest=H/'gilded_detail.png';gk.render_png(cam,dest,(800,900));outputs.append({'path':dest.relative_to(R).as_posix(),'sha256':c.sha(dest)})
(H/(gait+'_render_receipt.json')).write_text(json.dumps({'scene_sha256':rec['scene_sha256'],'framing':cameras,'frames':outputs,'method':'Native Cycles OptiX GPU,24samples (64 gilded close-up), original production shaders/hoplite lighting. No postpaint; original128frame/40fps period sampled20fps.'},indent=2)+'\n')
