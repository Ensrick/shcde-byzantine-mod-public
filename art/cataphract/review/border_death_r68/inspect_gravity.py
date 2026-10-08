from pathlib import Path
import bpy,json
H=Path(__file__).resolve().parent;W=Path('D:/CodexScratch/shcde-byzantine-mod/cataphract/border_death_r68')
bpy.ops.wm.open_mainfile(filepath=str(W/'Cataphract_Death_R68_Body.blend'))
s=bpy.context.scene
report={'body_scene_use_gravity':s.use_gravity,'body_scene_gravity':list(s.gravity)}
(H/'gravity_audit.json').write_text(json.dumps(report,indent=2),encoding='utf-8');print('## actual source gravity',report,flush=True)
