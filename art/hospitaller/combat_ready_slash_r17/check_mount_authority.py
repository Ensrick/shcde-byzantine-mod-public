"""Compare physical hand sockets against the author-reviewed R11 scene."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common_r17 import *

FIT_SOURCE = Path('C:/Users/danjo/AppData/Local/Temp/hospitaller-equipment-size-r11-20261009/candidate_n/equipment_size_r11.blend')
FIT_SHA = '6ae120ab3c9a7a17e839768c29eb8d4a62fa1b99e1c2c8c0cf9d4860882a86d1'


def capture(path, expected, at):
    assert sha(path) == expected
    bpy.ops.wm.open_mainfile(filepath=str(path), load_ui=False, use_scripts=False)
    scene, rig = bpy.context.scene, bpy.data.objects['Templar']
    scene.frame_set(at)
    gear = list(dict.fromkeys(SWORD+[n for row in json.loads(scene['r9_shields']).values()
        for n in row['objects']]+['R6 shield | templar_heater | Handle','R6 shield | templar_heater | Strap']))
    for n in gear:
        bpy.data.objects[n].hide_viewport = False
        bpy.data.objects[n].hide_set(False)
    fit.update()
    rows = {}
    for n in gear:
        bone = 'RightHand' if n in SWORD else 'LeftHand'
        obj = bpy.data.objects[n]
        mount = fit.world(rig,rig.pose.bones[P+bone]).inverted()@obj.matrix_world
        rows[n] = dict(bone=bone,matrix=[list(r) for r in mount],
            action=obj.animation_data.action.name if obj.animation_data and obj.animation_data.action else None,
            world_center=list(obj.matrix_world@(sum((v.co for v in obj.data.vertices),Vector())/len(obj.data.vertices))))
    return dict(source=str(path),sha256=expected,frame=at,mounts=rows,
        hand_positions={s:list(fit.position(rig,rig.pose.bones[P+s+'Hand'])) for s in ('Right','Left')})


def main():
    approved = capture(FIT_SOURCE,FIT_SHA,270)
    current = capture(SOURCE,SOURCE_SHA,121)
    comparison = {n:float(np.max(np.abs(np.array(row['matrix'])-np.array(current['mounts'][n]['matrix']))))
        for n,row in approved['mounts'].items()}
    selected=(SWORD+json.loads(bpy.context.scene['r9_shields'])['templar_heater']['objects']+
        ['R6 shield | templar_heater | Handle','R6 shield | templar_heater | Strap'])
    report = dict(approved=approved,current=current,max_matrix_errors=comparison,
        selected_socket_test_passed=max(comparison[n] for n in selected)<1e-4,
        excluded='Hidden unselected shields are not a calibrated motion authority in this review.')
    dump(ROOT/'selected_socket_authority.json',report)
    assert report['selected_socket_test_passed']
    print('SELECTED R11/R16 SOCKET AUTHORITY PASS',max(comparison[n] for n in selected),flush=True)


if __name__ == '__main__':
    main()
