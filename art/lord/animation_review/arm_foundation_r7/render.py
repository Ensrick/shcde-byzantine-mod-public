"""Actual saved R7 review; fixed lights. Never save diagnostic render edits."""
from pathlib import Path
R7_FILE=Path(__file__).resolve();p=R7_FILE.parent.parent/'tilted_guard_r5.py';__file__=str(p)
exec(compile(p.read_text().split("\nif MODE=='build':")[0],str(p),'exec'))
__file__=str(R7_FILE);HERE=R7_FILE.parent;sys.path.insert(0,str(HERE));import controls
meta=json.loads((HERE/'manifest.json').read_text());data=json.loads((HERE/'calibration.json').read_text())
assert sha(bpy.data.filepath)==meta['candidate_sha256']
for name,h in meta['scripts_sha256'].items():assert sha(name)==h
controls.validate(rig,data['setup']);controls.profile(rig,data['setup'])
cfg=json.loads((ART/'hoplite/sprites/sprite_config.json').read_text())
rs.setup_render(cfg,16);rs.setup_lights(cfg,cfg['lighting']['preset']);tint()
cam=gk.ensure_camera('Lord R7 calibrated arm review');frames=HERE/'frames';frames.mkdir(exist_ok=True)
views={'front':((0,-6,1.15),(0,0,1),2.48,(540,675)),
 'left':((6,0,1.15),(0,0,1),2.48,(540,675)),
 'quarter':((-4,-6,1.5),(0,0,1),2.48,(540,675)),
 'right':((-6,0,1.15),(0,0,1),2.48,(540,675)),
 'back':((0,6,1.15),(0,0,1),2.48,(540,675)),
 'hand':((2,-4,2.3),(.29,-.4,1.29),.52,(600,600)),
 'arm_front':((0,-6,1.18),(.25,-.18,1.24),.82,(600,600)),
 'arm_left':((6,0,1.18),(.25,-.18,1.24),.82,(600,600))}
if MODE=='probe':views={k:v for k,v in views.items() if k in ['front','left','hand']}
elif MODE=='rest':views={k:v for k,v in views.items() if k in ['quarter','right','back']}
elif MODE=='diagnostic':
 views={k:v for k,v in views.items() if k.startswith('arm_')}
 for n in ['Lord_R43_Settled_Cape','Lord_Cloak_Gold_Clasp','Lord_Cloak_Clasp_Emblem',
           'Lord_R42_Cloak_Clasp_Armor_Pin','Lord_Guard_R3_Bound_Sleeve_L','Lord_Guard_R3_Bound_Sleeve_R']:
  if n in bpy.data.objects:bpy.data.objects[n].hide_render=True
else:views={k:v for k,v in views.items() if not k.startswith('arm_')}
for name,(loc,target,scale,size) in views.items():
 cam.location=loc;cam.rotation_euler=(Vector(target)-cam.location).to_track_quat('-Z','Y').to_euler();cam.data.ortho_scale=scale
 gk.render_png(cam,frames/(name+'.png'),size);print('## R7 render '+name,flush=True)
receipt={'scene_sha256':meta['candidate_sha256'],'script_sha256':sha(__file__),
 'mode':MODE,'images':{n:sha(frames/(n+'.png')) for n in views},'saved_render_edits':False,
 'diagnostic':MODE=='diagnostic','lighting_preset':cfg['lighting']['preset'],'cycles_samples':16}
(HERE/('render_'+MODE+'.json')).write_text(json.dumps(receipt,indent=2))
