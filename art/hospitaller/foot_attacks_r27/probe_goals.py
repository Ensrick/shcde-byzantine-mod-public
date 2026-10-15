"""Sparse actual-goal reproduction, never a substitute for the full input gate."""
import argparse
import json
import sys
from pathlib import Path

import bpy

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / 'run_cloth_r26'))
from feedback import check_goals_many, dump, sha


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--stage', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args(sys.argv[sys.argv.index('--') + 1:])
    recipe = json.loads(args.stage.with_name('prepare.json').read_text())
    assert sha(args.stage) == recipe['candidate_sha256']
    args.out.mkdir(parents=True, exist_ok=False)
    (args.out / 'probe_goals.py').write_bytes(Path(__file__).read_bytes())
    bpy.ops.wm.open_mainfile(filepath=str(args.stage), load_ui=False, use_scripts=False)
    for obj in bpy.context.scene.objects:
        for mod in obj.modifiers:
            if mod.type == 'CLOTH':
                mod.show_viewport = mod.show_render = False
    cloak = bpy.data.objects['R26 | native cloak']
    cloth = next(mod for mod in cloak.modifiers if mod.type == 'CLOTH')
    fixtures = [obj for obj in cloth.collision_settings.collection.objects
                if obj.name != 'R26 | native mantle' and not obj.name.startswith(('R26 | immutable ', 'R26 | dense immutable '))]
    assert len(fixtures) == 17
    phases = (1., 360., 400., 413., 420., 440., 480., 720., 750., 800., 880., 961.)
    dump(args.out / 'scope.json', dict(status='SPARSE DIAGNOSTIC ONLY', phases=list(phases),
        stage_sha256=sha(args.stage), fixtures=[obj.name for obj in fixtures], native_simulation=False))
    check_goals_many(cloak, [(obj, obj.name, args.out / f'fixture_{index:02d}.json')
                            for index, obj in enumerate(fixtures)], phases=phases)


if __name__ == '__main__':
    main()
