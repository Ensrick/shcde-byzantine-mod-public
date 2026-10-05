"""Match death-copy rotation modes to the baked quaternion channels."""
import bpy,json,hashlib
from pathlib import Path
HERE=Path(__file__).resolve().parent;m=json.loads((HERE/'manifest.json').read_text());report=[]
for name in ('Vanguard_R95_Death_shield','Vanguard_R95_Death_sword','Vanguard_R95_Death_Scabbard'):
 o=bpy.data.objects[name];report.append(dict(name=name,before=o.rotation_mode,after='QUATERNION'));o.rotation_mode='QUATERNION'
out=Path(m['raw_render_root'])/'quaternion_bake';out.mkdir(exist_ok=True);dest=out/'vanguard_arrow_death_r95.blend';bpy.context.scene.frame_set(0);bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=str(dest),compress=True)
m.update(pre_mode_fix=dict(scene=m['scene'],sha256=m['sha256']),scene=str(dest),sha256=hashlib.sha256(dest.read_bytes()).hexdigest(),raw_render_root=str(out))
m['rejected_first_candidate']['reason']='Independent reopening found wrong prop rotation modes for quaternion bake, arm-derived launch and floor penetration. Intake was also changed to static-mesh coordinates to avoid dependency-graph ambiguity.'
(HERE/'rotation_mode_regression.json').write_text(json.dumps(dict(correction=report,reason='Quaternion curves are ignored by Euler-mode death copies; floor checks using intended matrices alone did not verify playback.'),indent=2)+'\n');(HERE/'manifest.json').write_text(json.dumps(m,indent=2)+'\n');print('## R95 prop quaternion modes corrected',report,flush=True)
