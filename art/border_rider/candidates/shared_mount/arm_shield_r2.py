"""R2: attach the existing shield to the bow forearm; preserve R1 body/action."""
import sys
import json
from mathutils import Matrix
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import review as base
import bow_arm_space
import small_shield
_stage = base.bid.Stage
def stage_with_space():
    stage = _stage()
    bow_arm_space.calibrate(stage)
    return stage
base.bid.Stage = stage_with_space

base.OUT = HERE / '_work' / 'arm_shield_r2'
_checks = base.rr.shield_crossings

def on_arm(_block):
    shields = base.rr._SCENE['shields']
    arm = shields['arm']
    if arm.parent is None:
        mount = json.loads((base.OUT / 'mount.json').read_text())
        rig = base.rr._SCENE['sc'].rig
        # Shift the two enarmes to the upper part of the board for a hanging
        # carry. Leave board, face, icon, rim, boss and carrying strap intact.
        enarmes = {i for p in arm.data.polygons
                   if arm.data.materials[p.material_index].name.endswith('_Leather')
                   for i in p.vertices if abs(arm.data.vertices[i].co.x) > .028}
        assert len(enarmes) == 16, 'Expected two 8-vertex loop boxes'
        for i in enarmes:
            v = arm.data.vertices[i]
            v.co.y = .13 if v.co.y < 0 else mount['drop'] + .056
            if v.co.z < -.0112:
                v.co.z = -mount['out'] + .01
        arm.matrix_world = rig.matrix_world @ rig.pose.bones['lowerarm_l'].matrix @ Matrix(mount['lowerarm_local_matrix'])
        base.br.parent_keep(arm, rig, 'lowerarm_l')
    arm.hide_render = False
    shields['saddle'].hide_render = True
    return arm

base.rr.carry_for = on_arm
base.rr.shield_crossings = lambda _obj: _checks(base.rr._SCENE['shields']['arm'])

if __name__ == '__main__':
    inputs = [Path(__file__), HERE / 'bow_arm_space.py', HERE / 'fit_arm_shield.py', HERE / 'small_shield.py', base.OUT / 'mount.json']
    frozen = {str(p.relative_to(base.REPO)): base.sha(p) for p in inputs}
    base.main()
    for p in inputs:
        assert base.sha(p) == frozen[str(p.relative_to(base.REPO))], 'R2 input changed during render'
    mode = sys.argv[sys.argv.index('--') + 1] if '--' in sys.argv else 'proof'
    file = base.OUT / f'{mode}_report.json'
    report = json.loads(file.read_text())
    report['r2_inputs_sha256'] = frozen
    report['correction'] = 'Elbow-side hanging shield; rigid lowerarm parent; adjusted whole bow-arm hold with original finger grip'
    report['shield_diameter_m'] = .392
    report['mount'] = json.loads((base.OUT / 'mount.json').read_text())
    report['shooting_clearance'] = 'Not yet tested; idle only'
    file.write_text(json.dumps(report, indent=2))
