"""Read-only fixed-collar contact reproduction at the actual failed phases."""
import argparse
import json
import sys
from pathlib import Path

import bpy
from mathutils.bvhtree import BVHTree

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / 'run_cloth_r26'))
from feedback import dump, fit, frame, sha
from geometry import contacts
from sewn_contact_trial import audit


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--stage', type=Path, required=True)
    parser.add_argument('--failed', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args(sys.argv[sys.argv.index('--') + 1:])
    recipe = json.loads(args.stage.with_name('prepare.json').read_text())
    assert sha(args.stage) == recipe['candidate_sha256']
    failed = json.loads(args.failed.read_text())
    assert failed['status'] == 'FAIL hard body/gear targets' and failed['frames'] == 1921
    hits = [(row['phase'], name, detail) for row in failed['rows']
            for name, detail in row['fixtures'].items() if detail['implicated_ids']]
    assert {name for _, name, _ in hits} == {'R26 | actual contact Helmet'}
    phases = sorted({1., 721., hits[0][0], hits[-1][0],
                     max(hits, key=lambda row: row[2]['face_deficits'])[0], 801., 881., 961.})
    args.out.mkdir(parents=True, exist_ok=False)
    (args.out / 'diagnose_mantle.py').write_bytes(Path(__file__).read_bytes())
    bpy.ops.wm.open_mainfile(filepath=str(args.stage), load_ui=False, use_scripts=False)
    for obj in bpy.context.scene.objects:
        for mod in obj.modifiers:
            if mod.type == 'CLOTH':
                mod.show_viewport = mod.show_render = False
    obj = bpy.data.objects['R26 | native mantle']
    cloth = next(mod for mod in obj.modifiers if mod.type == 'CLOTH')
    fixtures = [o for o in cloth.collision_settings.collection.objects
                if not o.name.startswith(('R26 | native ', 'R26 | immutable ', 'R26 | dense immutable '))]
    assert len(fixtures) == 17
    bad, hard = audit(obj, fixtures, args.out / 'sparse_hard_targets.json', phases=phases)
    helmet = bpy.data.objects['R26 | actual contact Helmet']
    rows = []
    for phase in phases:
        frame(phase)
        points, faces = fit.evaluated(obj)
        target = fit.evaluated(helmet)
        tree = BVHTree.FromPolygons(*target, all_triangles=True)
        selected = [face for face in faces if set(face) <= hard]
        contact = contacts(points, selected, set(range(len(points))) - hard, *target, margin=.009000000078231096)
        rows.append(dict(phase=phase, points=[dict(vertex=i, world=list(points[i]),
            nearest=list(tree.find_nearest(points[i])[0]), normal=list(tree.find_nearest(points[i])[1]),
            gap=tree.find_nearest(points[i])[3]) for i in failed['implicated_ids']], contact=contact))
    dump(args.out / 'diagnostic.json', dict(status='READ ONLY; actual failure reproduction',
        stage_sha256=sha(args.stage), failed_sha256=sha(args.failed), phases=phases,
        bad=sorted(bad), hard=len(hard), rows=rows, native_physics_run=False))


if __name__ == '__main__':
    main()
