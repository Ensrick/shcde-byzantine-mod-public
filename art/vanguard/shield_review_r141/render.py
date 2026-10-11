"""Source-material shield comparison, front and rear, without actor edits."""
import argparse, hashlib, importlib.util, json, sys
from pathlib import Path
import bpy
from mathutils import Vector

H=Path(__file__).resolve().parent;R=H.parents[2]
sys.path[:0]=[str(R/'art/tools'),str(R/'art/hoplite/sprites'),str(R/'art/cataphract/candidates/rear_trim_r7')]
import gear_kit as gk,render_sprites as rs,common as checks
ap=argparse.ArgumentParser();ap.add_argument('--out',type=Path,required=True)
a=ap.parse_args(sys.argv[sys.argv.index('--')+1:]);a.out.mkdir(parents=True,exist_ok=True)
def module(name,path):
 spec=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
source=next(x for x in json.loads((H.parent/'spathion_r130/inputs.json').read_text()) if x['kit']=='rest_javelin')
assert checks.sha(Path(source['path']))==source['sha256']
bpy.ops.wm.open_mainfile(filepath=source['path']);scene=bpy.context.scene
body={o.name:checks.mesh_hash(o) for o in scene.objects if o.type=='MESH' and o.name!='Vanguard_Kite_Shield'}
rigs={o.name:checks.rig_hash(o) for o in scene.objects if o.type=='ARMATURE'}
paint=module('_r141_kite_paint',H.parent/'appearance_r132/pattern_adapter.py')
pattern=next(x for x in json.loads((H.parent/'appearance_r127/artwork_manifest.json').read_text()) if x['key']=='diagonal_white')
paint.set_pattern(pattern);paint.set_team(None)
dark=module('_r141_installed_brightness',H.parent/'team_review_r134/materials.py');dark.apply()
carrier=bpy.data.objects['Vanguard_Kite_Shield']
cfg=json.loads((R/'art/hoplite/sprites/sprite_config.json').read_text());rs.setup_render(cfg,48);rs.setup_lights(cfg,cfg['lighting']['preset'])
scene.cycles.device='GPU';preferences=bpy.context.preferences.addons['cycles'].preferences;preferences.compute_device_type='CUDA';preferences.get_devices()
for device in preferences.devices:device.use=device.type=='CUDA'
assert any(d.use for d in preferences.devices)
scene.render.use_motion_blur=False
for ob in scene.objects:
 if ob.type=='MESH':ob.hide_render=True
cam=gk.ensure_camera('Vanguard_R141_ShieldProof');cam.data.type='ORTHO';cam.data.ortho_scale=1.48
corners=[carrier.matrix_world@Vector(p) for p in carrier.bound_box];center=sum(corners,Vector())/8
front=(carrier.matrix_world.to_3x3()@Vector((0,1,0))).normalized()
images=[]
def render(label,objects):
 assert any(not ob.hide_render for ob in objects),('Empty visible gear selection',label)
 for side,sign in [('front',1),('rear',-1)]:
  cam.location=center+sign*front*3;cam.rotation_euler=(center-cam.location).to_track_quat('-Z','Y').to_euler();scene.camera=cam
  rs.set_view(scene,'Standard','None')
  file=a.out/(label+'_'+side+'_neutral.png');gk.render_png(cam,file,(600,840));images.append({'name':file.name,'sha256':checks.sha(file)})
  saved=paint.apply_mask(objects);rs.set_view(scene,'Raw','None')
  file=a.out/(label+'_'+side+'_mask.png');gk.render_png(cam,file,(600,840));images.append({'name':file.name,'sha256':checks.sha(file)})
  paint.restore_mask(saved)
carrier.hide_render=False;render('original_kite',[carrier]);carrier.hide_render=True
provider=module('_r141_original_triangle',H.parent/'game_ready_r138/triangle_patterns.py')
carrier.hide_render=False
gear=provider.install('diagonal_white',carrier);gear.refresh()
objects=[ob for ob in gear.objects.values() if ob.type=='MESH']
render('installed_triangle',objects)
correction=module('_r141_correction',H/'adapter.py');correction.apply('diagonal_white',gear);gear.refresh()
render('corrected_triangle',[ob for ob in objects if not ob.hide_render])
assert all(checks.mesh_hash(bpy.data.objects[n])==value for n,value in body.items())
assert all(checks.rig_hash(bpy.data.objects[n])==value for n,value in rigs.items())
assert checks.sha(Path(source['path']))==source['sha256']
record={'state':'PROPOSED shield-source correction; author review pending; no sprite export/install',
 'source':source,'pattern':'diagonal_white','camera':'Identical orthographic front/rear shield cameras at original rigid mount',
 'brightnessGain':.8,'changes':gear.correction_receipt,'bodyGeometryRigSourcePreserved':True,
 'images':images,'limits':'White diagonal proof only. Gold stripes use their own original kite material; other paintings retain their approved donor front. Complete action/facing export pending.'}
(a.out/'receipt.json').write_text(json.dumps(record,indent=2)+'\n')
print('R141 SOURCE SHIELD COMPARISON COMPLETE',flush=True)
