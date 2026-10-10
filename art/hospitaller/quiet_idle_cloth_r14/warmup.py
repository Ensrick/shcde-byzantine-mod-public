"""Add native pre-roll only; preserve the complete visible quiet body action."""
import argparse
import json
import math
import sys
from pathlib import Path

import bpy

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'sword_inspection_idle_r12'))
from common import prior, sha
sys.path.insert(0,str(Path(__file__).resolve().parent))
from catch import action_digest


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--source',type=Path,required=True)
    p.add_argument('--out',type=Path,required=True)
    a = p.parse_args(sys.argv[sys.argv.index('--')+1:])
    a.out.mkdir(parents=True,exist_ok=False)
    r = json.loads(a.source.with_name('build.json').read_text())
    assert sha(a.source) == r['candidate_sha256']
    bpy.ops.wm.open_mainfile(filepath=str(a.source),load_ui=False,use_scripts=False)
    scene,rig = bpy.context.scene,bpy.data.objects['Templar']
    old = rig.animation_data.action
    old.use_fake_user = True
    protected = action_digest(old)
    new = old.copy()
    new.name = 'Foot R14B | quiet idle with longer native pre-roll'
    for slot in new.slots:
        for curve in prior.ac.channelbag(new,slot).fcurves:
            first = curve.keyframe_points[0].co.y
            for key in curve.keyframe_points:
                key.co.x += 60
                key.handle_left.x += 60
                key.handle_right.x += 60
            curve.keyframe_points.insert(1,first)
            curve.update()
    prior.ac.play(rig,new)
    assert action_digest(old) == protected
    comparisons = []
    for original_frame in range(61,302):
        prior.ac.play(rig,old)
        scene.frame_set(original_frame)
        original = {b.name:tuple(b.rotation_quaternion) for b in rig.pose.bones}
        prior.ac.play(rig,new)
        scene.frame_set(original_frame+60)
        assert all(tuple(b.rotation_quaternion) == original[b.name] for b in rig.pose.bones)
        comparisons.append(dict(old=original_frame,new=original_frame+60,error=0))
    scene.frame_start,scene.frame_end = 121,361
    scene.frame_set(121)
    bpy.context.preferences.filepaths.save_version = 0
    result = a.out/'inspection_precloth.blend'
    bpy.ops.wm.save_as_mainfile(filepath=str(result),compress=True)
    r['source_action_hashes'][old.name] = protected
    r.update(source=str(a.source),source_sha256=sha(a.source),candidate=str(result),candidate_sha256=sha(result),
        action=new.name,start=121,end=361,warmup=120,complete_visible_pose_comparisons=comparisons,
        allowed='Extra60 native settling frames; complete visible body action unchanged')
    (a.out/'build.json').write_text(json.dumps(r,indent=2)+'\n')
    print('LONGER PRE-ROLL SAVED',r['candidate_sha256'],len(comparisons),flush=True)


if __name__ == '__main__':
    main()
