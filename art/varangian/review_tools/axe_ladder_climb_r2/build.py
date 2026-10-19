import bpy,sys,json
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from common import *
from carry import *
assert sha(SOURCE)==SOURCE_SHA
bpy.ops.wm.open_mainfile(filepath=str(SOURCE),load_ui=False);sc=bpy.context.scene
sc.frame_set(0);bpy.data.objects['Shared_Humanoid_Height'].rotation_euler.z=0;bpy.context.view_layer.update()
params=json.loads((S/'fit_parameters.json').read_text()) if (S/'fit_parameters.json').exists() else dict(dx=0,dy=0,dz=0)
fit=configure(**{k:params[k] for k in ['dx','dy','dz']})
bpy.data.objects['Ground'].hide_render=True;bpy.context.preferences.filepaths.save_version=0
candidate=S/'candidate.blend';assert not candidate.exists()
bpy.ops.wm.save_as_mainfile(filepath=str(candidate),compress=True)
record('manifest.json',dict(candidate=str(candidate),candidate_sha256=sha(candidate),source=str(SOURCE),source_sha256=SOURCE_SHA,frames=[0,144],fps=30,axe=AXE,loop=LOOP,suspension=SUSP,fit=fit,scope='Only rigid axe/suspension mounts and new loop bridge change; all body/finger/cloth/shield/ladder motion unchanged.',author_review='pending',deployment='None'))
print('RIGHT_FORWARD_AXE_SAVED',sha(candidate),fit,flush=True)
