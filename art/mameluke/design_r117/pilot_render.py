from pathlib import Path
import sys,json,importlib.util
import bpy,numpy as np
H=Path(__file__).parent;O=Path('C:/Users/danjo/AppData/Local/CodexArt/shcde-mameluke-design/design_r117');n=json.loads((H/'scale_ordinary_saber_native_palette.json').read_text());bpy.ops.wm.open_mainfile(filepath=n['scene'])
spec=importlib.util.spec_from_file_location('r117_render_helpers',H.parent/'design_r93/fit.py');render=importlib.util.module_from_spec(spec);spec.loader.exec_module(render);cam=render.setup_render(8);s=bpy.context.scene;s.render.threads_mode='FIXED';s.render.threads=2;s.cycles.use_denoising=True;s.render.use_persistent_data=True
prefs=bpy.context.preferences.addons['cycles'].preferences;prefs.compute_device_type='OPTIX';prefs.get_devices()
for d in prefs.devices:d.use=d.type=='OPTIX'
s.cycles.device='GPU';folder=O/'pilot_current_palette';assert not folder.exists();folder.mkdir()
for phase in [1,80,150,193,233]:
 s.frame_set(phase);bpy.context.view_layer.update()
 for view,direction in {'game':[-.7,1,-.704745817],'side':[1,0,-.2],'front':[0,1,-.18]}.items():
  render.old.gk.aim_camera(cam,(0,0,1.1),direction,4.2);render.old.gk.render_png(cam,folder/f'{phase}_{view}.png',(640,640))
print('## current-scale ordinary death pilot15 native views ready',flush=True)
