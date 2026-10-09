"""Verify the actual force pulse on reopened native scene and raw trajectory."""
import bpy, json, hashlib
from pathlib import Path
from mathutils import Vector
R=Path(__file__).absolute().parents[4];O=R/'art/varangian/review/sword_disease_r5'
d=json.loads((O/'body_physics.json').read_text(encoding='utf-8'))
p=O/'Body_Bullet_Authoring.blend'
assert hashlib.sha256(p.read_bytes()).hexdigest()==d['authoring_sha256']
bpy.ops.wm.open_mainfile(filepath=str(p),load_ui=False)
sc=bpy.context.scene;sc.frame_set(0)
objects={n:bpy.data.objects['Bullet '+n] for n in d['impulse_seed']['segments']}
samples=[]
for f in range(9):
    sc.frame_set(f);bpy.context.view_layer.update()
    wanted=Vector((0,-4 if 2<=f<=6 else 0,-9.81))
    assert (sc.gravity-wanted).length<1e-5
    assert all(o.rigid_body.kinematic==(f<2) for o in objects.values())
    samples.append({'frame':f,'actual_scene_acceleration_m_s2':list(sc.gravity)})
old=json.loads((R/'art/varangian/review/sword_disease_r4/body_physics.json').read_text(encoding='utf-8'))
baseline=old['rows'][8]['matrices']['Head'][1][3]-old['rows'][0]['matrices']['Head'][1][3]
candidate=d['rows'][8]['matrices']['Head'][1][3]-d['rows'][0]['matrices']['Head'][1][3]
assert candidate<baseline-.025, ('Force has insufficient observed motion',baseline,candidate)
report={'all_passed':True,'authoring_sha256':d['authoring_sha256'],'force_pulse':d['force_pulse'],'native_acceleration_samples':samples,'baseline_r4_head_y_displacement_by8_m':baseline,'candidate_head_y_displacement_by8_m':candidate,'limits':'Verifies actual native acceleration pulse/release and observed trajectory change. Global horizontal acceleration approximates a shove, not a calibrated external point-contact force or proof of natural motion.'}
(O/'impulse_checks.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
print('NATIVE_IMPULSE_SEED_PASS',flush=True)
