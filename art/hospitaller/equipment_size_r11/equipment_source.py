"""Read-only exact-source dimensions; unique module name avoids R9 probe collision."""
import json
import sys
from pathlib import Path

import bpy
from mathutils import Vector

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent/'rest_arm_tuck_r10'))
import build as prior

SOURCE = Path('C:/Users/danjo/AppData/Local/Temp/hospitaller-rest-arm-tuck-r10-20261009/candidate_e/rest_arm_tuck_r10.blend')
HASH = '216ebbbc0e2fd75e4328ce02d84280b28004f4f810f7c430e4acb915494b196c'


def main():
    assert prior.sha(SOURCE) == HASH
    receipt = json.loads(SOURCE.with_name('fit.json').read_text())
    bpy.ops.wm.open_mainfile(filepath=str(SOURCE), load_ui=False, use_scripts=False)
    scene, rig = bpy.context.scene, bpy.data.objects['Templar']
    scene.frame_set(270)
    result = {'source_sha256': HASH, 'objects': {}, 'shields': json.loads(scene['r9_shields'])}
    hand = rig.pose.bones[prior.P+'RightHand']
    axis = (prior.fit.world(rig, hand).to_quaternion() @ Vector(receipt['r8_sword_axis'])).normalized()
    for choice, data in result['shields'].items():
        prior.select(scene, choice)
        for name in data['objects']:
            o = bpy.data.objects[name]
            p, f = prior.fit.evaluated(o)
            result['objects'][name] = dict(origin=list(o.matrix_world.translation),
                bounds=[[min(v[i] for v in p), max(v[i] for v in p)] for i in range(3)],
                dimensions=list(o.dimensions),matrix=[list(row) for row in o.matrix_world],
                vertices=len(o.data.vertices),modifiers=[m.type for m in o.modifiers],
                parent=o.parent.name if o.parent else None)
    prior.select(scene, 'templar_heater')
    result['blade_world_axis'] = list(axis)
    for name in prior.SWORD:
        o = bpy.data.objects[name]
        p, f = prior.fit.evaluated(o)
        result['objects'][name] = dict(vertices=len(o.data.vertices),
            local_bounds=[[min(v.co[i] for v in o.data.vertices),max(v.co[i] for v in o.data.vertices)] for i in range(3)],
            axial_bounds=[min(v.dot(axis) for v in p),max(v.dot(axis) for v in p)],
            local_axis=list((o.matrix_world.to_3x3().inverted() @ axis).normalized()),
            modifiers=[m.type for m in o.modifiers], matrix=[list(row) for row in o.matrix_world])
    out = Path('C:/Users/danjo/AppData/Local/Temp/hospitaller-equipment-size-r11-20261009')
    out.mkdir(parents=True,exist_ok=False)
    (out/'source_inventory.json').write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps(result),flush=True)


if __name__ == '__main__':
    main()
