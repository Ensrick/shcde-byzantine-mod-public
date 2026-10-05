"""Read-only left-overhand feasibility probe; no saved scene or guard pass."""
from pathlib import Path
RECIPE=Path(__file__).with_name('tilted_guard_r5.py')
exec(compile(RECIPE.read_text().split("\nif MODE=='build':")[0],str(RECIPE),'exec'))
assert sha(bpy.data.filepath)=='5acec56f53a42be26d27bb5d7407212c9ddbc635aaf0c7a64b282acb5e219ee2'
meta=json.loads((OUT/'manifest.json').read_text())
AXIS=Vector(meta['shaft_axis_world']);PALMS={s:Vector(d['target_palm_world_m']) for s,d in meta['palms'].items()}
source=rig.animation_data.action;source.use_fake_user=True
draft=source.copy();draft.name='R6_READ_ONLY_LEFT_PROBE';ac.play(rig,draft)
bag=ac.channelbag(draft)
for fc in list(bag.fcurves):
 if any(fc.data_path.startswith(f'pose.bones["{p}_l"]') for p in ['upperarm','lowerarm','hand']):bag.fcurves.remove(fc)
for n in ['upperarm_l','lowerarm_l','hand_l']:rig.pose.bones[n].matrix_basis=Matrix(BASE['protected']['joints'][n])
bpy.context.view_layer.update();cal=calibrate('l')
# Probe the target inversion separately from any acceptance bounds. This is
# deliberately not an audit/pass; record feasibility before choosing rig edits.
fn=RECIPE.read_text().split('def fit_arm(s,cal):')[1].split('\ndef contacts():')[0]
fn='def probe_fit(s,cal):'+fn
fn=fn.replace('tw=-AXIS','tw=AXIS').replace('range(-90,91,5)','range(-175,176,5)')
fn=fn.replace("c['wrist_swing']<=8 and abs(c['wrist_twist'])<=45", "c['wrist_swing']<=8")
exec(compile(fn,str(__file__),'exec'))
try:report=probe_fit('l',cal)
except AssertionError as error:report={'failure':str(error)}
dest=ART/'lord/animation_review/guard_r6_left_overhand';dest.mkdir(exist_ok=True)
(dest/'feasibility_probe.json').write_text(json.dumps(report,indent=2))
print('## Left overhand feasibility only',json.dumps(report),flush=True)
