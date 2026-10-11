"""Native complete downward lance with representative shield shapes; no live-rig turns."""
from pathlib import Path
import bpy,json,sys,numpy as np
from mathutils import Vector
H=Path(__file__).resolve().parent;R=H.parents[3];W=H/'_work'
sys.path[:0]=[str(R/'art/tools'),str(R/'art/hoplite/sprites'),str(R/'art/cataphract/candidates/rear_trim_r7')]
import gear_kit as gk,render_sprites as rs,common as c
def read(p):return json.loads(p.read_text(encoding='utf8'))
def write(p,x):p.write_text(json.dumps(x,indent=2)+'\n',encoding='utf8')
dependencies=[H/'check.py',H/'render.py',H/'inventory.py',H.parent/'shield_packages_r100/load.py',H.parent/'shield_packages_r100/catalog.json',R/'art/tools/gear_kit.py',R/'art/hoplite/sprites/render_sprites.py',R/'art/hoplite/sprites/sprite_config.json',R/'art/cataphract/candidates/rear_trim_r7/common.py',H.parent/'shield_collision_r71/contact_geometry.py',H.parent/'sprite_pilot_r96/approved_sources.json',H.parent/'scale_actions_r94/author_approval.json',H.parent/'scale_movement_r92/shield_mount_reference.json',H.parent/'shield_elbow_r81/baseline_and_reference.json']
inputs={p.relative_to(R).as_posix():c.sha(p) for p in dependencies}
extra=[H/'setup.py',H/'verify_saved.py',H.parent/'scale_actions_r94/downward_scene_receipt.json',R/'art/cataphract/candidates/right_arm_guard_r1/controls.py',R/'art/cataphract/candidates/right_arm_guard_r1/guard.py',W/'original_evaluated_signatures.json',W/'package_carrier_local_geometry.json']
inputs.update({p.relative_to(R).as_posix():c.sha(p) for p in extra})
inputs.update({p.relative_to(R).as_posix():c.sha(p) for p in [H/'authority.py',H/'authority.json',H.parent/'downward_lance_r67/README.md']})
write(H/'recipe_manifest.json',{'inputs':inputs,'scope':'Frozen review recipes/dependencies at native-render dispatch; exact native source and libraries separately pinned in checks/catalog. No game/dependency changes.'})
checks=read(H/'checks.json');source=R/checks['candidate'];assert c.sha(source)==checks['candidate_sha256'];bpy.ops.wm.open_mainfile(filepath=str(source));s=bpy.context.scene
assert all(c.mesh_hash(bpy.data.objects[n])==v for n,v in checks['original_meshes'].items())
assert all(c.material_hash(bpy.data.materials[n])==v for n,v in checks['original_materials'].items())
cfg=read(R/'art/hoplite/sprites/sprite_config.json');rs.setup_render(cfg,16);rs.setup_lights(cfg,cfg['lighting']['preset']);s.render.threads=2
prefs=bpy.context.preferences.addons['cycles'].preferences;prefs.compute_device_type='OPTIX';prefs.get_devices();gpu=[d for d in prefs.devices if d.type=='OPTIX'];assert gpu
for d in prefs.devices:d.use=d in gpu
s.cycles.device='GPU';print('## R104 native scoped GPU',[(d.name,d.type) for d in gpu],flush=True)
catalog=read(H.parent/'shield_packages_r100/catalog.json');variants={e['key']:[bpy.data.objects[n] for n in e['parts']] for e in catalog['entries']}
selected=['almond_kite/chevrons_white','sentinel_round/flower_border'];body=[bpy.data.objects[n] for n in checks['body_surfaces']]
def select(key):
 for k,parts in variants.items():
  for o in parts:o.hide_render=k!=key
def frame(f):s.frame_set(int(f),subframe=f-int(f));bpy.context.view_layer.update()
directions={'quarter':(-.65,1,-.35),'side':(1,0,-.18),'rear':(-.7,-.7,-.32)}
matrices={n:np.array(Vector(d).normalized().to_track_quat('-Z','Y').to_matrix()) for n,d in directions.items()};bounds={n:[np.full(3,np.inf),np.full(3,-np.inf)] for n in directions}
# Fixed cameras bound the complete sampled loop and both representative shapes.
# No actor/hierarchy rotation or pose-dependent fitting.
for f in range(0,100,4):
 frame(f);v=np.concatenate([gk.world_mesh(o)[0] for o in body]+[gk.world_mesh(o)[0] for k in selected for o in variants[k]]);assert np.isfinite(v).all()
 for n,m in matrices.items():q=v@m;bounds[n][0]=np.minimum(bounds[n][0],q.min(0));bounds[n][1]=np.maximum(bounds[n][1],q.max(0))
cameras={n:{'target':(matrices[n]@((a+b)/2)).tolist(),'direction':directions[n],'ortho':float(max(b[0]-a[0],b[1]-a[1])*1.13)} for n,(a,b) in bounds.items()}
cam=gk.ensure_camera('R104 Fixed Native Shield Review');outputs=[]
def render(dest,res,meta):
 assert not dest.exists();dest.parent.mkdir(parents=True,exist_ok=True);gk.render_png(cam,dest,res);outputs.append(dict(meta,path=dest.relative_to(R).as_posix(),sha256=c.sha(dest)))
for key in selected:
 select(key)
 for view,v in cameras.items():
  gk.aim_camera(cam,v['target'],v['direction'],v['ortho'])
  for f in range(0,100,4):
   frame(f);render(W/'renders'/key/view/f'p{f:03d}.png',(480,480),{'kind':'motion','key':key,'view':view,'frame':f})
  print('## R104 complete native motion view',key,view,flush=True)
for key in variants:
 select(key);frame(0)
 for view in ['quarter','rear']:
  v=cameras[view];gk.aim_camera(cam,v['target'],v['direction'],v['ortho']);render(W/'gallery'/key/(view+'.png'),(640,640),{'kind':'gallery','key':key,'view':view,'frame':0})
 print('## R104 native actor gallery',key,flush=True)
# Actual close arm/hand support inspection, no rig or shield pose edits.
for key in selected:
 select(key)
 for f in [0,16]:
  frame(f);rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];pb=rig.pose.bones;target=(rig.matrix_world@((pb['upperarm_l'].head+pb['hand_l'].head)/2));target.z+=.03
  for view,d in {'front':(0,1,-.05),'left':(1,0,-.1),'rear':(0,-1,-.08)}.items():
   gk.aim_camera(cam,target,d,1.1);render(W/'close'/key/f'{view}_{f:03d}.png',(720,720),{'kind':'close','key':key,'view':view,'frame':f})
contact_rows=[(sum(sum(v.values()) for v in p['crossings'].values()),key,p) for key,v in checks['variants'].items() for p in v['crossing_phases']]
if contact_rows:
 _,contact_key,contact_phase=max(contact_rows,key=lambda x:x[0]);contact_frame=contact_phase['frame'];contact_targets=sorted({n for bodies in contact_phase['crossings'].values() for n in bodies})
else:contact_key='almond_kite/chevrons_white';contact_frame=34;contact_targets=['Cataphract_R9_Joined_Poll_Face_Armor']
select(contact_key);frame(contact_frame)
# Camera-only focus: the full horse body's bounds would hide the head detail.
# The contact checker still measures all body surfaces, without this exclusion.
focus_targets=[n for n in contact_targets if n!='Kenchoo_Body_CC0_Gaits_PROOF'];assert focus_targets
region=np.concatenate([gk.world_mesh(o)[0] for o in variants[contact_key]]+[gk.world_mesh(bpy.data.objects[n])[0] for n in focus_targets])
for view,d in directions.items():
 m=matrices[view];q=region@m;a=q.min(0);b=q.max(0);gk.aim_camera(cam,m@((a+b)/2),d,float(max(b[0]-a[0],b[1]-a[1])*1.3));render(W/'contact'/f'{view}_region.png',(900,900),{'kind':'contact','key':contact_key,'view':view,'frame':contact_frame})
assert all(c.mesh_hash(bpy.data.objects[n])==v for n,v in checks['original_meshes'].items())
assert all(c.material_hash(bpy.data.materials[n])==v for n,v in checks['original_materials'].items())
assert c.sha(source)==checks['candidate_sha256'];assert c.sha(R/checks['source'])==checks['source_sha256']
assert all(c.sha(R/p)==v for p,v in inputs.items())
write(H/'render_receipt.json',{'candidate_sha256':checks['candidate_sha256'],'source_sha256':checks['source_sha256'],'cameras':cameras,'samples':16,'motion_sampling':'native0,4,...96 at10fps; complete100frame/40fps source action2.5sec','files':outputs,'scope':'One steel finish. Diagnostic compatibility evidence, not promotion. Complete native source actor; no hierarchy rotation.150 motion frames,32 actor gallery,12 arm closeups and3 source-phase shield/horse region closeups. Source/R100 shaders retained; existing native shield color depth is not a new team-color proposal. No atlas/game install or author fit approval.'})
print('## R104 native render complete',len(outputs),flush=True)
