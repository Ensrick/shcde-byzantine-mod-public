"""Disposable equipped endpoint diagnostic, never a completed action or export."""
from pathlib import Path
F=Path(__file__).resolve();p=F.parent.parent/'tilted_guard_r5.py';__file__=str(p)
exec(compile(p.read_text().split("\nif MODE=='build':")[0],str(p),'exec'))
__file__=str(F);ROOT=F.parent;sys.path.insert(0,str(ROOT.parent/'fists_r8/aligned'));sys.path.insert(0,str(ROOT))
import left_controls as lc,right_controls as rc,controls
data=json.loads((ROOT/'endpoint_targets.json').read_text());fit=json.loads((ROOT/'endpoint_fit.json').read_text())['frames'][-1];target=data['frames'][-1]
scene.frame_set(44);bpy.context.view_layer.update()
for s,module in [('l',lc),('r',rc)]:
 controls.configure(module,rig,target['arms'][s]['setup'],apply=True,attack_wrist=True)
 module.set_pose(rig,target['arms'][s]['setup'],**fit['arms'][s]['controls'])
bpy.data.objects['Lord_Drawn_Spathion'].matrix_world=Matrix(target['weapon_world_matrix'])
cfg=json.loads((ART/'hoplite/sprites/sprite_config.json').read_text());rs.setup_render(cfg,8);rs.setup_lights(cfg,cfg['lighting']['preset']);tint()
cam=gk.ensure_camera('R15 endpoint diagnostic')
for name,location in [('quarter',(-4,-6,1.95)),('side',(-6,0,1.7)),('front',(0,-6,1.7))]:
 cam.location=location;cam.rotation_euler=(Vector((0,0,1.3))-cam.location).to_track_quat('-Z','Y').to_euler();cam.data.ortho_scale=3.1
 gk.render_png(cam,ROOT/'endpoint'/f'{name}.png',(480,640));print('## Endpoint rendered',name,flush=True)
