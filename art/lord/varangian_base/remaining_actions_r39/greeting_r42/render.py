"""Current production appearance/cameras for actual R42 poses; no source save."""
import ast,hashlib,json,sys,time
from pathlib import Path
import bpy
import numpy as np
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view

OWN=Path(__file__).resolve().parent;REPO=OWN.parents[4]
sys.path[:0]=[str(OWN/'actor_adapter'),str(REPO/'art/tools'),str(OWN.parent/'media')]
from action_guard import guard_source_arm_with_hands
import pixel_guard
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
def require(ok,why):
 if not ok:raise RuntimeError(why)
def read(p):return json.loads(Path(p).read_text(encoding='utf-8'))
def function_load(path,names,namespace):
 tree=ast.parse(path.read_text(encoding='utf-8'));functions=[n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name in names]
 assert set(n.name for n in functions)==set(names)
 exec(compile(ast.Module(body=functions,type_ignores=[]),str(path),'exec'),namespace)

out=Path(sys.argv[-1]);plan_path=out.with_name(out.name+'_PLAN.json');plan=read(plan_path)
require(sha(bpy.data.filepath)==plan['scene_sha256'],'Actual candidate differs from render plan')
out.mkdir(parents=True,exist_ok=False)
profile=read(plan['hand_profile']);require(sha(plan['hand_profile'])==plan['hand_profile_sha256'],'Hand profile changed')
reset=read('C:/CodexArtBackups/lord-varangian/arm_reset_r26/reset_v5/reset.json')
rig=bpy.data.objects['Lord_R26_Original_Quaternius_Arm_Rig'];raw=bpy.data.objects['Lord_R26_Original_Quaternius_Arms']
body=bpy.data.objects['Shared_Humanoid_CC0_Rig'];scene=bpy.context.scene
require(bpy.data.objects['Lord_Mace'].hide_render,'Greeting must have no visible mace')
expected_visible=sorted(o.name for o in bpy.data.objects if o.type=='MESH' and not o.hide_render)
for o in bpy.data.objects:
 if o.name in expected_visible:require(not o.hide_viewport and not o.hide_get(),'Render/depsgraph mismatch '+o.name)
require(not any(m.type=='CLOTH' and (m.show_viewport or m.show_render) for o in bpy.data.objects for m in o.modifiers),'Render only replays solved cloth; never launch a hidden simulation')
setup=REPO/'art/hoplite/sprites/render_sprites.py';config=REPO/'art/hoplite/sprites/sprite_config.json'
require(sha(setup)=='51d45f16ba195982ccfbd5607c2f599cbe12cf5da06223c4889a4169ab1c96a8','Approved setup source changed')
require(sha(config)=='dbb18422e54d3e1bdd5ab787f5d92490ecab1be20e7f0c5e9605defa970dd087','Approved lighting config changed')
namespace=dict(bpy=bpy,Vector=Vector)
function_load(setup,('setup_render','set_view','setup_lights'),namespace)
cfg=read(config);namespace['setup_render'](cfg,32);lights=namespace['setup_lights'](cfg,cfg['lighting']['preset'])
scene.render.engine='BLENDER_EEVEE_NEXT';scene.eevee.taa_render_samples=32;scene.eevee.use_raytracing=False
scene.render.threads=2;scene.render.threads_mode='FIXED';scene.render.use_stamp=False;scene.render.film_transparent=False
scene.render.resolution_x,scene.render.resolution_y=480,576;scene.render.resolution_percentage=100
appearance=OWN.parent/'signature_memory/rest_eevee_motion_v1/render_eevee.py'
appearance_ns=dict(bpy=bpy,require=require);function_load(appearance,('appearance',),appearance_ns)
display=appearance_ns['appearance'](dict(cape_object=plan.get('cape_object')))
target=Vector((0,-.04,1.02));records=[];started=time.monotonic()
known_masked_empty={'Male_Peasant_Feet','Varangian_Armour_Torso'}
for view,direction in plan['views'].items():
 folder=out/view;folder.mkdir();camera=bpy.data.objects.new('R42 '+view,bpy.data.cameras.new('R42 '+view));scene.collection.objects.link(camera)
 camera.location=target+Vector(direction);camera.rotation_euler=(target-camera.location).to_track_quat('-Z','Y').to_euler()
 camera.data.type='ORTHO';camera.data.ortho_scale=2.8;camera.data.clip_start=.01;camera.data.clip_end=100;scene.camera=camera
 for index,frame in enumerate(plan['frames']):
  scene.frame_set(int(frame),subframe=float(frame)%1);bpy.context.view_layer.update()
  guard_source_arm_with_hands(rig,raw,reset,profile,min(float(frame),profile['frames'][-1]))
  require(bpy.data.objects['Lord_Mace'].hide_render,'Mace unexpectedly visible')
  require(sorted(o.name for o in bpy.data.objects if o.type=='MESH' and not o.hide_render)==expected_visible,'Visible model parts changed')
  dg=bpy.context.evaluated_depsgraph_get();bounds=[];empty=[]
  for name in expected_visible:
   if name=='Ground':continue
   ob=bpy.data.objects[name];ev=ob.evaluated_get(dg)
   if len(ev.data.vertices)==0:
    require(name in known_masked_empty and len(ev.data.polygons)==0,'Unexpected empty evaluated geometry '+name)
    empty.append(name);continue
   for point in ev.bound_box:
    projected=world_to_camera_view(scene,camera,ev.matrix_world@Vector(point));bounds.append(tuple(projected))
  b=np.asarray(bounds);require(np.isfinite(b).all() and np.min(b[:,2])>0,'Nonfinite/behind-camera geometry')
  require(np.min(b[:,:2])>=.005 and np.max(b[:,:2])<=.995,('Model exceeds fixed camera',view,frame,b[:,:2].min(axis=0).tolist(),b[:,:2].max(axis=0).tolist()))
  path=folder/(str(index).zfill(4)+'.png');scene.render.filepath=str(path);bpy.ops.render.render(write_still=True)
  pixel=pixel_guard.blender_png(path,(480,576))
  records.append(dict(view=view,index=index,frame=frame,file=str(path),sha256=sha(path),pixels=pixel,
   intentionally_masked_empty=empty))
  if index%30==0:print('R42_RENDER',view,index,'/',len(plan['frames']),flush=True)
require(sha(bpy.data.filepath)==plan['scene_sha256'],'Source changed during read-only rendering')
(out/'RENDER.json').write_text(json.dumps(dict(status='COMPLETE_ACTUAL_R42_RENDER_BANK',scene_sha256=plan['scene_sha256'],
 plan_sha256=sha(plan_path),scope=plan['scope'],records=records,seconds=time.monotonic()-started,
 dimensions=[480,576],engine='BLENDER_EEVEE_NEXT',samples=32,target=list(target),ortho_scale=2.8,
 team_display=display,lights=lights,source_saved=False,cloth_solved=False,author_accepted=False),indent=2)+'\n',encoding='utf-8')
print('R42_RENDER_COMPLETE',out,flush=True)
