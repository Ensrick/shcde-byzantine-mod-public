"""Actual frozen cloak/gear catch regression over every published phase."""
import argparse
import json
import sys
from pathlib import Path

import bpy

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent/'sword_inspection_idle_r12'))
from common import fit, prior, sha, SWORD


def action_digest(action):
    rows = []
    for slot in action.slots:
        bag = prior.ac.channelbag(action,slot)
        if bag:
            for curve in bag.fcurves:
                rows.append([slot.identifier,curve.data_path,curve.array_index,curve.extrapolation,
                    [[list(k.co),list(k.handle_left),list(k.handle_right),k.handle_left_type,
                        k.handle_right_type,k.interpolation,k.easing] for k in curve.keyframe_points]])
    assert len(rows) > 100
    return prior.actions.__globals__['preserve'].digest(rows)


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--source',type=Path,required=True)
    p.add_argument('--out',type=Path,required=True)
    p.add_argument('--expect-catch',action='store_true')
    p.add_argument('--preserve-action-source',type=Path)
    a = p.parse_args(sys.argv[sys.argv.index('--')+1:])
    bpy.ops.wm.open_mainfile(filepath=str(a.source),load_ui=False,use_scripts=False)
    scene = bpy.context.scene
    rig = bpy.data.objects['Templar']
    preserved_action = None
    if a.preserve_action_source:
        expected_action = rig.animation_data.action
        actual = action_digest(expected_action)
        with bpy.data.libraries.load(str(a.preserve_action_source),link=False) as (source,target):
            assert expected_action.name in source.actions
            target.actions = [expected_action.name]
        wanted = action_digest(target.actions[0])
        assert actual == wanted,'Approved inspection curves changed'
        preserved_action = dict(source=str(a.preserve_action_source),source_sha256=sha(a.preserve_action_source),
            exact_active_action_curves=True,curve_sha256=actual)
    cape = bpy.data.objects['R12 | frozen native cloak']
    body = bpy.data.objects['Foot R1 | body']
    assert not cape.hide_render and len(cape.data.vertices) > 1000
    phases = []
    bake = json.loads(a.source.with_name('bake.json').read_text())
    frames = (61,106,256,271,286,301) if a.expect_catch else range(bake['start'],bake['end']+1,2)
    for frame in frames:
        scene.frame_set(frame)
        surface = fit.evaluated(cape)
        assert len(surface[0]) > 1000 and len(surface[1]) > 1000
        glove = prior.regions.selection(body,['RightHand','RightHandThumb','RightHandIndex','RightHandMiddle','RightHandRing','RightHandPinky'],.35)
        assert glove[2]['vertices'] > 20 and glove[2]['triangles'] > 20
        contacts = {name:len(fit.crossings(*surface,*fit.evaluated(bpy.data.objects[name])))
            for name in SWORD+['Foot R1 | short sheath']}
        contacts['right glove'] = len(fit.crossings(*surface,*glove[:2]))
        phases.append(dict(frame=frame,contacts=contacts))
        if frame%30 == 1:
            print('CATCH REGRESSION PHASE',frame,contacts,flush=True)
    maxima = {name:max(r['contacts'][name] for r in phases) for name in phases[0]['contacts']}
    clear = not any(maxima.values())
    report = dict(source_sha256=sha(a.source),phases=phases,maxima=maxima,clear=clear,
        expected='RED baseline' if a.expect_catch else 'GREEN candidate',
        active_action_preservation=preserved_action,
        scope='Actual sampled full-thickness cloak crossings against four sword parts, glove, sheath. Not body containment or continuous-time collision proof.')
    a.out.write_text(json.dumps(report,indent=2)+'\n')
    assert not clear if a.expect_catch else clear, maxima
    print('EXPECTED CATCH RESULT',report['expected'],maxima,flush=True)


if __name__ == '__main__':
    main()
