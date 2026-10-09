"""Read-only current equipped appearance, neutral + actual 3D team-mask passes."""
import argparse,json,sys,importlib.util
from pathlib import Path
import bpy
from mathutils import Vector
H=Path(__file__).resolve().parent;R=H.parents[2]
ap=argparse.ArgumentParser();ap.add_argument('--out',type=Path,required=True)
a=ap.parse_args(sys.argv[sys.argv.index('--')+1:]);a.out.mkdir(parents=True,exist_ok=True)
sys.path[:0]=[str(R/'art/tools'),str(R/'art/hoplite/sprites'),str(R/'art/cataphract/candidates/rear_trim_r7')]
import gear_kit as gk,render_sprites as rs,common as checks
def module(name,path):
 s=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
paint=module('r132paint',H.parent/'appearance_r132/pattern_adapter.py')
fit=module('r131fit',H.parent/'spathion_r131/fit.py')
row=next(x for x in json.loads((H.parent/'spathion_r130/inputs.json').read_text()) if x['kit']=='rest_javelin')
p=Path(row['path']);assert checks.sha(p)==row['sha256']
bpy.ops.wm.open_mainfile(filepath=str(p));scene=bpy.context.scene
meshes={o.name:checks.mesh_hash(o) for o in scene.objects if o.type=='MESH'}
rigs={o.name:checks.rig_hash(o) for o in scene.objects if o.type=='ARMATURE'}
indices={o.data:tuple(f.material_index for f in o.data.polygons) for o in scene.objects if o.type=='MESH'}
attachment=fit.apply()
# This frozen R129 source already contains R127 materials: do NOT install twice.
shield=bpy.data.objects[paint.TARGET];assert 'R125_TeamTint' in shield.data.materials[1].node_tree.nodes
pattern=next(x for x in json.loads((H.parent/'appearance_r127/artwork_manifest.json').read_text()) if x['key']=='flower_border')
paint.set_pattern(pattern);paint.set_team(None)
cfg=json.loads((R/'art/hoplite/sprites/sprite_config.json').read_text());rs.setup_render(cfg,48);rs.setup_lights(cfg,cfg['lighting']['preset'])
scene.cycles.device='GPU';pref=bpy.context.preferences.addons['cycles'].preferences;pref.compute_device_type='CUDA';pref.get_devices()
for d in pref.devices:d.use=d.type=='CUDA'
assert any(d.use for d in pref.devices)
scene.render.use_motion_blur=False;bpy.data.objects['Ground'].hide_render=True
visible=[o for o in scene.objects if o.type=='MESH' and not o.hide_render];images=[]
team=[{'name':m.name,'strength':float(m.get('team_mask_strength',.94)),'region':m.get('team_mask_node','whole material')} for m in {m for o in visible for m in o.data.materials if m} if m.get('team_colour')]
for view in ['close','native']:
 if view=='close':
  cam=gk.ensure_camera('Vanguard_R133_Review');gk.aim_camera(cam,Vector((0,0,1.02)),(.28,1,-.32),2.65);res=(600,750)
 else:
  cam=rs.Camera(cfg).cam;res=(384,384)
 rs.set_view(scene,'Standard','None')
 f=a.out/(view+'_neutral.png');gk.render_png(cam,f,res);images.append({'name':f.name,'sha256':checks.sha(f)})
 saved=paint.apply_mask(visible)
 assert all(tuple(f.material_index for f in data.polygons)==v for data,v in indices.items())
 rs.set_view(scene,'Raw','None')
 f=a.out/(view+'_mask.png');gk.render_png(cam,f,res);images.append({'name':f.name,'sha256':checks.sha(f)})
 paint.restore_mask(saved);rs.set_view(scene,'Standard','None')
assert all(checks.mesh_hash(bpy.data.objects[n])==v for n,v in meshes.items())
assert all(checks.rig_hash(bpy.data.objects[n])==v for n,v in rigs.items())
assert all(tuple(f.material_index for f in data.polygons)==v for data,v in indices.items())
assert checks.sha(p)==row['sha256']
out={'state':'PROPOSED palette brightness review; unchanged neutral brightness, no export/install','source':row,'attachment':attachment,'pattern':pattern['key'],'lighting':cfg['lighting']['preset'],'native_camera':cfg['camera'],'native_ppm':cfg['px_per_m'],'team_materials':team,'mask_index_roundtrip':'pass','body_meshes_rigs_source_bytes_preserved':True,'images':images}
(a.out/'receipt.json').write_text(json.dumps(out,indent=2)+'\n');print('R133 NEUTRAL AND MASK REVIEW COMPLETE',flush=True)
