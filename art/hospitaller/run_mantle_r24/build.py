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
    args = p.parse_args(sys.argv[sys.argv.index('--')+1:])
    args.out.parent.mkdir(parents=True, exist_ok=True)
    assert shutil.disk_usage(args.out.parent).free > 4*1024**3, 'Insufficient output drive space'
    implementation = HERE.parent/'alert_mantle_run_head_r23/build.py'
    spec = importlib.util.spec_from_file_location('r23_run_mantle_implementation', implementation)
    r23 = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(r23)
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
    recipe = SimpleNamespace(source=args.source, out=args.out, warmup=240,
        quality=16, collision_quality=12, body_margin=.035, shield_margin=.08,
        mantle_stage_colliders=True, solid_normals=True, closed_body=True,
        fit_seed=True, dominant_body=True, closed_shield=True, fit_no_neck=True,
        shoulder_margin=.065, protect_collar=True, only_hard_exclusion=True)
    r23.mantle_candidate(recipe, report, before)


if __name__ == '__main__':
    main()
