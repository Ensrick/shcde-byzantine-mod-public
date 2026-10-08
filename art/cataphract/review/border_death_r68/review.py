"""Fresh reopened preservation, native constraints and actual render geometry."""
from pathlib import Path
import bpy,json,sys,numpy as np,hashlib,math
from mathutils import Vector,Matrix
H=Path(__file__).resolve().parent;R=H.parents[3];W=Path('D:/CodexScratch/shcde-byzantine-mod/cataphract/border_death_r68')
sys.path[:0]=[str(H),str(R/'art/tools'),str(R/'art/border_rider'),str(R/'art/cataphract/candidates/right_arm_guard_r1'),str(R/'art/cataphract/candidates/rear_trim_r7'),str(R/'art/varangian/gear'),str(R/'art/hoplite/sprites')]
import controls,common as c,gear_kit as gk,render_sprites as rs
from cache_display import coords
rec=json.loads((H/'scene_receipt.json').read_text());path=W/rec['scene'];assert c.sha(path)==rec['sha256'];bpy.ops.wm.open_mainfile(filepath=str(path))
scene=bpy.context.scene;rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];horse=bpy.data.objects['AnimalArmature'];pres=json.loads((H/'body_fitting.json').read_text());setup=pres['native_arm_setup']
initial=json.loads((H/'source_inventory.json').read_text())['recipient']['rigs'][rig.name]['bones']
assert all(c.material_hash(bpy.data.materials[n])==v for n,v in pres['protected_materials'].items())
allowed=['Cataphract_R6_Front_Quarter_Armor','Cataphract_R7_Hind_Quarter_Armor','Cataphract_Native_Cloth_Cloak_R1','Cataphract_Plume']
allowed+=[row['mesh'] for row in json.loads((H/'cloth_native.json').read_text())['rebound_edges']]
mesh_changes=[n for n,v in pres['protected_meshes'].items() if n not in allowed and c.mesh_hash(bpy.data.objects[n])!=v];assert not mesh_changes,mesh_changes
rest_error=max(abs(a-b) for n,m in pres['rest_bones'].items() for ra,rb in zip(m,rig.data.bones[n].matrix_local) for a,b in zip(ra,rb));assert rest_error<2e-6
mount=Matrix(json.loads((R/'art/cataphract/review/border_lance_r66/preservation.json').read_text())['lance_fixed_mount']);lance=bpy.data.objects['Cataphract_Lance'];socket=bpy.data.objects['Cataphract_Right_Palm_Socket_R1']
mode=sys.argv[sys.argv.index('--')+1] if '--' in sys.argv else 'check';visible=[o for o in scene.objects if o.type=='MESH' and not o.hide_render and not o.hide_get()]
rows=[];world_cache={};corpse=None;held_surfaces=None
for f in np.arange(1,193.5,.5):
 scene.frame_set(int(f),subframe=float(f)%1);bpy.context.view_layer.update();controls.validate(rig,setup)
 finger=max(abs(a-b) for n,m in pres['protected_fingers'].items() for ra,rb in zip(m,rig.pose.bones[n].matrix_basis) for a,b in zip(ra,rb));assert finger<2e-6,(f,finger)
 translation_error=max((rig.pose.bones[n].matrix_basis.to_translation()-Matrix(info['basis']).to_translation()).length for n,info in initial.items() if n!='pelvis')
 scale_error=max((rig.pose.bones[n].matrix_basis.to_scale()-Matrix(info['basis']).to_scale()).length for n,info in initial.items())
 assert translation_error<3e-6 and scale_error<3e-6,(f,translation_error,scale_error)
 grip=None
 if f<=14:
  expected=socket.matrix_world@mount@Vector((0,0,1.375));actual=lance.matrix_world@Vector((0,0,1.375));grip=(actual-expected).length
 surfaces={o.name:coords(o) for o in visible};lows={n:float(q[:,2].min()) for n,q in surfaces.items()};surface_drift=0
 if f>=153:
  if held_surfaces is None:held_surfaces=surfaces
  else:surface_drift=max(float(np.abs(q-held_surfaces[n]).max()) for n,q in surfaces.items())
 assert surface_drift<2e-5,(f,'final corpse surface drift',surface_drift)
 body={a.name:{b.name:np.array(a.matrix_world@b.matrix) for b in a.pose.bones} for a in [rig,horse]};drift=0
 if f>=113:
  if corpse is None:corpse=body
  else:drift=max(float(np.abs(body[a][n]-corpse[a][n]).max()) for a in corpse for n in corpse[a])
 rows.append({'frame':float(f),'finger_error':finger,'other_local_joint_translation_error_m':translation_error,'local_bone_scale_error':scale_error,'early_grip_error_m':grip,'lowest_z':min(lows.values()),'lowest_mesh':min(lows,key=lows.get),'floor_below_minus_2mm':{n:z for n,z in lows.items() if z<-.002},'dead_body_matrix_drift':drift,'final_corpse_surface_drift_m':surface_drift})
 if f%1==0:world_cache[str(int(f))]=body
 if int(f)%24==1 and f%1==0:print('## actual saved pose',f,rows[-1]['lowest_z'],rows[-1]['floor_below_minus_2mm'],flush=True)
faults=[r for r in rows if r['floor_below_minus_2mm'] or (r['early_grip_error_m'] is not None and r['early_grip_error_m']>.004) or r['dead_body_matrix_drift']>5e-6]
report={'scene_sha256':rec['sha256'],'samples':len(rows),'native_constraints':'original guarded right arm: hierarchy/rest/limits/influences/local offsets and scales checked; not universal anatomical proof','mesh_changes_outside_allowed_cloth':mesh_changes,'original_materials_unchanged':True,'rest_error':rest_error,'checks':rows,'faults':faults,'coverage':'193 integer +192 half phases: actual visible evaluated geometry floor, original fist bases/native right-arm bounds, pre-release grip and dead body hold. No general skin-self collision or continuous-contact certification.'}
(H/'reopened_checks.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
print('## floor/attachment faults',len(faults),flush=True)
if mode=='check':assert not faults,('Actual equipped phase failures',len(faults));sys.exit(0)
cfg=json.loads((R/'art/hoplite/sprites/sprite_config.json').read_text());rs.setup_render(cfg,12);rs.setup_lights(cfg,cfg['lighting']['preset']);scene.render.threads=2
cam=gk.ensure_camera('Cataphract_R68_Ordinary_Death_Review')
views={'game':(-.65,1,-math.tan(math.radians(30))),'right':(1,0,-.38),'opposite':(-.7,-.7,-.38)}
for name,direction in views.items():
 frames=[1,25,49,73,113,193] if mode=='probe' else range(1,194,2)
 for f in frames:
  scene.frame_set(f);bpy.context.view_layer.update();gk.aim_camera(cam,(.8,-.05,1.15),direction,6);gk.render_png(cam,W/('finished_probe' if mode=='probe' else 'full')/name/f'p{f:03d}.png',(540,540))
 print('## rendered',name,flush=True)
