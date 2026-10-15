"""Locate failed native versus linear-frozen contacts; never promote a carrier."""
import argparse
import json
import sys
from pathlib import Path

import bpy
import numpy as np

LOCAL = Path(__file__).resolve().parent
sys.path.insert(0, str(LOCAL.parent / 'run_cloth_r26'))
from feedback import dump, fit, frame, sha


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--pass-dir', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args(sys.argv[sys.argv.index('--') + 1:])
    folder = args.pass_dir
    failed = json.loads((folder / 'mantle_0_carrier.json').read_text())
    assert failed['status'] == 'FAIL invalid actual carrier'
    phase = failed['rows'][-1]['phase']
    assert phase == 764.5 and failed['rows'][-1]['body_gear']['R26 | actual contact Foot R1 | body'] == 4
    args.out.mkdir(parents=True, exist_ok=False)
    (args.out / 'diagnose_output.py').write_bytes(Path(__file__).read_bytes())
    source = folder / 'mantle_0_inspection.blend'
    bpy.ops.wm.open_mainfile(filepath=str(source), load_ui=False, use_scripts=False)
    obj = bpy.data.objects['R26 | native mantle']
    cloth = next(m for m in obj.modifiers if m.type == 'CLOTH')
    cache_present = cloth.point_cache.is_baked
    bank = np.load(folder / 'mantle_0_native.npz')['local']
    carrier = obj.copy()
    carrier.data = obj.data.copy()
    carrier.name = 'R27 | output diagnostic only'
    bpy.context.scene.collection.objects.link(carrier)
    if carrier.data.shape_keys:
        carrier.shape_key_clear()
    for mod in list(carrier.modifiers):
        if mod.type in ('CLOTH', 'COLLISION'):
            carrier.modifiers.remove(mod)
        else:
            mod.show_viewport = mod.show_render = mod.type != 'SMOOTH'
    for item in bpy.context.scene.objects:
        for mod in item.modifiers:
            if mod.type == 'CLOTH':
                mod.show_viewport = mod.show_render = False
    body = bpy.data.objects['R26 | actual contact Foot R1 | body']
    rows = []
    for at in (763., 764., 764.25, 764.5, 764.75, 765., 766.):
        frame(at)
        lo = int(at) - 1
        alpha = at % 1
        values = bank[lo] if alpha == 0 else bank[lo] * (1 - alpha) + bank[lo + 1] * alpha
        carrier.data.vertices.foreach_set('co', np.asarray(values, dtype=np.float32).ravel())
        carrier.data.update()
        fit.update()
        surface = fit.evaluated(carrier)
        target = fit.evaluated(body)
        pairs = fit.crossings(*surface, *target)
        details = [dict(cloth_triangle=int(a), body_triangle=int(b), cloth_ids=list(surface[1][a]),
            body_ids=list(target[1][b]), cloth_points=[list(surface[0][i]) for i in surface[1][a]],
            body_points=[list(target[0][i]) for i in target[1][b]]) for a, b in pairs]
        row = dict(phase=at, linear_body_pairs=len(pairs), details=details)
        if cache_present:
            cloth.show_viewport = cloth.show_render = True
            fit.update()
            actual = fit.evaluated(obj)
            row.update(native_body_pairs=len(fit.crossings(*actual, *target)),
                native_linear_world_error=float(np.abs(np.asarray(actual[0]) - np.asarray(surface[0])).max()))
            if alpha == 0:
                assert row['native_linear_world_error'] < 2e-6, 'Saved cache does not reproduce original native bank'
            cloth.show_viewport = cloth.show_render = False
        rows.append(row)
    dump(args.out / 'diagnostic.json', dict(status='READ ONLY; failure localization, no correction',
        source_sha256=sha(source), bank_sha256=sha(folder / 'mantle_0_native.npz'),
        failed_carrier_gate_sha256=sha(folder / 'mantle_0_carrier.json'), saved_native_cache_present=cache_present,
        rows=rows, no_bake=True, no_scene_save=True))
    print('R27 OUTPUT LOCALIZATION COMPLETE', cache_present, flush=True)


if __name__ == '__main__':
    main()
