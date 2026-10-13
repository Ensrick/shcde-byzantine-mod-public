"""Fresh native run mantle on the exact raised-head R23 run, no body edits."""
import argparse
import importlib.util
import json
import shutil
import sys
from pathlib import Path
from types import SimpleNamespace

import bpy

HERE = Path(__file__).resolve().parent
EXPECTED = '7838321c98551a4ece7057c37de07abe23226a48cbb1fa9ad73b81df875df5e8'


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--source', type=Path, required=True)
    p.add_argument('--out', type=Path, required=True)
    p.add_argument('--bridge-left', action='store_true')
    p.add_argument('--closed-straps', action='store_true')
    p.add_argument('--bridge-margin', type=float, default=.065)
    p.add_argument('--actual-body', action='store_true')
    p.add_argument('--left-margin', type=float, default=.035)
    p.add_argument('--relative-inputs', action='store_true')
    args = p.parse_args(sys.argv[sys.argv.index('--')+1:])
    args.out.parent.mkdir(parents=True, exist_ok=True)
    assert shutil.disk_usage(args.out.parent).free > 4*1024**3, 'Insufficient output drive space'
    implementation = HERE.parent/'alert_mantle_run_head_r23/build.py'
    spec = importlib.util.spec_from_file_location('r23_run_mantle_implementation', implementation)
    r23 = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(r23)
    if args.bridge_left or args.closed_straps or args.actual_body or args.left_margin != .035 or args.relative_inputs:
        extra_spec = importlib.util.spec_from_file_location('r24_extra_inputs', HERE/'extra_inputs.py')
        extra = importlib.util.module_from_spec(extra_spec)
        extra_spec.loader.exec_module(extra)
        import collision_input
        if args.relative_inputs:
            clock_spec = importlib.util.spec_from_file_location('r24_exact_input_clock', HERE/'input_clock.py')
            clock = importlib.util.module_from_spec(clock_spec)
            clock_spec.loader.exec_module(clock)
            collision_input.key_tracks = clock.relative_tracks
        original_body_builder = r23.closed_body
        if args.actual_body:
            assert not args.bridge_left
            surface_spec=importlib.util.spec_from_file_location('r24_surface_body',HERE/'surface_body.py')
            surface=importlib.util.module_from_spec(surface_spec)
            surface_spec.loader.exec_module(surface)

        def augmented_body(fit, frame, prior, end, collection, **kwargs):
            objects, receipts = (surface.closed_surface(fit,frame,prior,end,collection) if args.actual_body
                else original_body_builder(fit, frame, prior, end, collection, **kwargs))
            for obj in objects:
                if obj.name.endswith(('mixamorig:LeftArm','mixamorig:LeftShoulder')):
                    obj.collision.thickness_outer=args.left_margin
            if args.bridge_left:
                body = bpy.data.objects['Foot R1 | body']
                groups = {g.index:g.name for g in body.vertex_groups}
                ids = [v.index for v in body.data.vertices if any(groups[g.group] in
                    ('mixamorig:LeftShoulder','mixamorig:LeftArm') and g.weight>.05 for g in v.groups)]
                assert ids
                obj, info = extra.closed_selection(body,ids,'R24 | source-tracked left shoulder arm bridge',
                    end,collection,fit,frame,prior,collision_input.key_tracks,.020,args.bridge_margin)
                objects.append(obj)
                receipts.append(info)
            if args.closed_straps:
                for name in ('R6 shield | templar_heater | Strap','R9 support | templar_heater | Strap 0'):
                    source = bpy.data.objects[name]
                    obj, info = extra.closed_selection(source,list(range(len(source.data.vertices))),
                        'R24 | source-tracked closed '+name,end,collection,fit,frame,prior,
                        collision_input.key_tracks,.012,.035)
                    objects.append(obj)
                    receipts.append(info)
            return objects, receipts

        r23.closed_body = augmented_body
    assert r23.sha(args.source) == EXPECTED
    report = json.loads(args.source.with_name('bake.json').read_text())
    assert report['candidate_sha256'] == EXPECTED
    args.out.mkdir(parents=True, exist_ok=False)
    bpy.ops.wm.open_mainfile(filepath=str(args.source), load_ui=False, use_scripts=False)
    for action in bpy.data.actions:
        action.use_fake_user = True
    for material in bpy.data.materials:
        material.use_fake_user = True
    before = r23.compact_assets()
    report.update(baseline=str(args.source), baseline_sha256=EXPECTED,
        correction_round='R24 native run mantle; R23 helper internal object names retained',
        implementation_sha256=r23.sha(implementation),
        collision_helper_sha256=r23.sha(implementation.with_name('collision_input.py')))
    report['run_specific_inputs'] = dict(left_bridge=args.bridge_left,closed_straps=args.closed_straps,
        left_bridge_margin=args.bridge_margin,
        actual_body_surface=args.actual_body,
        left_arm_shoulder_margin=args.left_margin,
        relative_collision_inputs=args.relative_inputs,
        input_clock_sha256=r23.sha(HERE/'input_clock.py') if args.relative_inputs else None,
        surface_body_sha256=r23.sha(HERE/'surface_body.py') if args.actual_body else None,
        adapter_sha256=r23.sha(Path(__file__)),
        extra_inputs_sha256=r23.sha(HERE/'extra_inputs.py') if args.bridge_left or args.closed_straps else None)
    recipe = SimpleNamespace(source=args.source, out=args.out, warmup=240,
        quality=16, collision_quality=12, body_margin=.035, shield_margin=.08,
        mantle_stage_colliders=True, solid_normals=True, closed_body=True,
        fit_seed=True, dominant_body=True, closed_shield=True, fit_no_neck=True,
        shoulder_margin=.065, protect_collar=True, only_hard_exclusion=True)
    r23.mantle_candidate(recipe, report, before)


if __name__ == '__main__':
    main()
