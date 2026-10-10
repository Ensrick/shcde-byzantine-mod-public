"""Controlled elastic-goal trial on the initial-shell-clear rest construction.

Only120 mass-group weights1->.999 change. Nominal targets remain exact.
Blender4.4 pow4(weight)<.999 selects goal springs instead of rigid pin flags.
No body/weapon/model/material/margin/mass/solver/self/object-exclusion change.
Actual attachment drift is measured; no exact physical pin claim is made.
"""
from pathlib import Path
import hashlib,json,numpy as np
soft_base=Path(__file__).with_name('native_fitted_rest_v1.py')
soft_sha=hashlib.sha256(soft_base.read_bytes()).hexdigest()
def apply_soft_sewn_weights():
    global actual_pins
    assert len(pins)==120 and all(w==1 for w in actual_pins.values())
    group.add(pins,.999,'REPLACE')
    actual_pins={vertex.index:g.weight for vertex in cloth.data.vertices for g in vertex.groups if g.group==group.index and g.weight>0}
    assert set(actual_pins)==set(pins) and all(abs(w-.999)<1e-7 and w**4<.999 for w in actual_pins.values())
    (out/'soft_goal_setup.json').write_text(json.dumps(dict(weights={str(i):w for i,w in actual_pins.items()},weight=.999,
        expected_rigid_flags_from_source=0,goal_spring_stiffness=1,nominal_targets_unchanged=True,
        source_reference='https://raw.githubusercontent.com/blender/blender/v4.4.0/source/blender/blenkernel/intern/cloth.cc',
        scope='Actual RNA group values; expected nonrigid classification derived from Blender4.4 pow4/SOFTGOALSNAP source, not a C-memory flag inspection. Physical drift/full cloth still require measurement.'),indent=2))
    print('## Actual120 goal weights.999; goal spring mode expected',flush=True)
code=soft_base.read_text();marker="code=code.replace(marker,f'lord_outward_edits.extend({edits!r})\\n'+marker)"
assert code.count(marker)==1
edits=[('compare_fitted_goals()', 'compare_fitted_goals(); apply_soft_sewn_weights()'),
       ("observations.append(dict(frame=f,crossings=hits,minimum_z=float(q[:,2].min())))",
        "goal=np.array([tuple(cloth.data.shape_keys.key_blocks[f'Neckline target {f:03d}'].data[i].co) for i in pins]);errors=np.linalg.norm(q[pins]-goal,axis=1);clasp_errors=[float(errors[pins.index(i)]) for i in FRONT_PINS];observations.append(dict(frame=f,crossings=hits,minimum_z=float(q[:,2].min()),maximum_goal_error_m=float(errors.max()),maximum_clasp_goal_error_m=max(clasp_errors)))")]
code=code.replace(marker,f'edits.extend({edits!r})\n'+marker)
exec(compile(code,str(soft_base),'exec'),globals())
report.update(actual_goal_weight=.999,physical_pins_exact=False,baseline_fitted_adapter_sha256=soft_sha,
    scope='Complete native cloak with120 elastic goal weights.999 on body-clear fitted initial rest; same nominal goals/source body/weapon/armour/actions/materials/UV/topology/solver/mass/colliders. Physical attachment drift measured, not exact pins. No raw/display projection, collision exclusions, wind/noise, sprites or install. Full saved and visual gates remain.')
(out/'report.json').write_text(json.dumps(report,indent=2))
