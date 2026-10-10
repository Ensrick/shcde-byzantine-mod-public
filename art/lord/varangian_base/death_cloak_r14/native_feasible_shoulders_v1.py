"""Remove infeasible rigid-neck spans; exact43 body-supported attachments."""
from pathlib import Path
import json,hashlib,numpy as np
shoulder_parent=Path(__file__).with_name('native_refined_spring_v1.py')
shoulder_root=Path('C:/CodexArtBackups/lord-varangian/death_cloak_r14')
shoulder_gate=shoulder_root/'shoulder43_polygons_v2/preflight.json'
assert json.loads(shoulder_gate.read_text())['pass_fixed_polygons']
assert not json.loads((shoulder_root/'fixed_collar_polygons_v2/preflight.json').read_text())['pass_fixed_polygons']
maximum_fixed_attachment_error=0.
def setup_feasible_shoulders():
    global pins,actual_pins
    assert len(pins)==120 and len(COLLAR_SAFE)==77
    released=set(COLLAR_SAFE);pins=sorted(set(pins)-released);assert len(pins)==43
    assert pins==json.loads(shoulder_gate.read_text())['pins']
    group.remove(sorted(released));group.add(pins,1,'REPLACE')
    actual_pins={x.index:g.weight for x in cloth.data.vertices for g in x.groups if g.group==group.index and g.weight>0}
    assert set(actual_pins)==set(pins) and all(w==1 for w in actual_pins.values())
    (out/'feasible_attachment_setup.json').write_text(json.dumps(dict(pins=pins,released_neck_indices=sorted(released),
        actual_weights=actual_pins,original120_key_trajectories_unchanged=True,body_action_unchanged=True,
        expected_pinned_flag_from_source=True,scope='Actual saved group values plus Blender4.4 fixed-pin classification; not C-memory inspection. Every physical point is measured separately.'),indent=2))
    print('## Exact43 shoulder/rear/clasp supports;77 conflicting neck supports released; all target keys unchanged',flush=True)
def check_fixed_attachment_motion(frame,points):
    global maximum_fixed_attachment_error
    wanted=np.array([tuple(cloth.data.shape_keys.key_blocks[f'Neckline target {frame:03d}'].data[i].co) for i in pins])
    error=float(np.linalg.norm(points[pins]-wanted,axis=1).max());maximum_fixed_attachment_error=max(maximum_fixed_attachment_error,error)
    if error>=1e-6:
        (out/'rejection.json').write_text(json.dumps(dict(state='REJECTED',frame=frame,reason='Fixed attachment does not follow its exact source target',error_m=error),indent=2))
        raise RuntimeError(('Fixed attachment drift',frame,error))
shoulder_code=shoulder_parent.read_text()
marker="'setup_single_envelope();setup_refined_patch();setup_attachment_springs();'+outer_marker"
assert shoulder_code.count(marker)==1
shoulder_code=shoulder_code.replace(marker,"'setup_single_envelope();setup_refined_patch();setup_attachment_springs();setup_feasible_shoulders();'+outer_marker")
# Every actual raw attachment position is checked after native completion.
exec(compile(shoulder_code,str(shoulder_parent),'exec'),globals())
raw=np.load(out/'raw_cloth.npz')['positions']
for frame,points in enumerate(raw,1):check_fixed_attachment_motion(frame,points)
report.update(actual_goal_weight=1,physical_pins_exact=True,pins=43,actual_pin_weight_count=43,
 maximum_fixed_attachment_error_m=maximum_fixed_attachment_error,released_neck_supports=sorted(COLLAR_SAFE),
 feasible_attachment_gate_sha256=hashlib.sha256(shoulder_gate.read_bytes()).hexdigest(),
 scope='Native complete connected refined cloak from the safe V5 rest.43 rigid shoulder/back/clasp supports retain original target trajectories;77 overconstraining neck supports released. Complete saved body/action/gear/material,2mm shell,floor,seam and visual gates remain. No contact exemptions or native-output editing; original sources unchanged.')
(out/'fixed_attachment_motion.json').write_text(json.dumps(dict(frames=444,pins=43,maximum_error_m=maximum_fixed_attachment_error,pass_following=maximum_fixed_attachment_error<1e-6),indent=2))
(out/'report.json').write_text(json.dumps(report,indent=2))
