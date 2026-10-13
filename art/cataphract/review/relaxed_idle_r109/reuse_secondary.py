"""Prove local collision/anchor equivalence before sharing the gentle idle bake.

Different horse heads do not authorize copying physics by name. Compare actual
equipped surfaces and all anchors through both complete native actions first.
"""
from pathlib import Path
import bpy, sys, json, numpy as np
from mathutils import Matrix
sys.path.insert(0, str(Path(__file__).resolve().parent))
from native import *

mode = 'head_shake'
assert not (W / f'{mode}_protected.json').exists()
gentle = read(W / 'head_turn_protected.json')
settle = read(settle_path('head_turn'))
assert settle['two_converged_cycles']
cache = np.load(cloth_path('head_turn'))['last_cycle']
inputs = np.load(W / 'head_turn_input_A.npz')
setup = read(H / 'head_turn_setup_receipt.json')
targets = setup['colliders']
reference_surfaces = {}

p = R / gentle['source']['scene']
assert sha(p) == gentle['source']['scene_sha256']
bpy.ops.wm.open_mainfile(filepath=str(p))
s = bpy.context.scene
for f in range(145):
    s.frame_set(f)
    bpy.context.view_layer.update()
    reference_surfaces[f] = {n: gk.world_mesh(bpy.data.objects[n])[0] for n in targets}

rec = read(H.parent / 'current_rest_r97' / f'{mode}_scene_receipt.json')
p = R / rec['scene']
assert sha(p) == rec['scene_sha256']
bpy.ops.wm.open_mainfile(filepath=str(p))
s = bpy.context.scene
s.frame_set(0)
bpy.context.view_layer.update()
assets = protected()
rig = bpy.data.objects['Shared_Humanoid_CC0_Rig']
horse = bpy.data.objects['AnimalArmature']
helmet = bpy.data.objects['R97_Cataphract_Helmet']
plume = bpy.data.objects['R97_Cataphract_Plume']
rows, poses, chests, heads, plumes = [], [], [], [], []
cape_front = float(cache[:, :, 1].min())
for f in range(145):
    s.frame_set(f)
    bpy.context.view_layer.update()
    ch = np.array(rig.matrix_world @ rig.pose.bones['spine_03'].matrix)
    he = np.array(helmet.matrix_world)
    pl = raw(plume)
    errors = {'chest': float(np.max(np.abs(ch - inputs['chests'][f]))),
              'helmet': float(np.max(np.abs(he - inputs['helmets'][f]))),
              'plume': float(np.max(np.abs(pl - inputs['plume'][f])))}
    assert max(errors.values()) < 3e-6, (f, errors)
    surfaces = {}
    for n in targets:
        a = reference_surfaces[f][n]
        b = gk.world_mesh(bpy.data.objects[n])[0]
        assert a.shape == b.shape, (f, n)
        distances = np.linalg.norm(a - b, axis=1)
        changed = distances > 4e-6
        entry = {'maximum_difference_m': float(distances.max()),
                 'changed_vertices': int(changed.sum())}
        if changed.any():
            # Only the horse's far-forward head/neck may differ. Cloth wind has
            # no obstacle shadowing; all other collision geometry must match.
            assert n == 'Kenchoo_Body_CC0_Gaits_PROOF', (f, n, entry)
            changed_back = float(max(a[changed, 1].max(), b[changed, 1].max()))
            clearance = cape_front - changed_back
            entry['changed_region_to_entire_cloth_front_gap_m'] = clearance
            assert clearance > .15, (f, n, clearance)
        surfaces[n] = entry
    rows.append({'frame': f, 'anchor_errors_m': errors, 'surfaces': surfaces})
    poses.append({o.name: c.rig_hash(o) for o in [rig, horse]})
    chests.append(ch); heads.append(he); plumes.append(pl)
    if f % 36 == 0:
        print('## R109 actual idle secondary equivalence phase', f, flush=True)

np.savez_compressed(W / f'{mode}_input_A.npz', cape=inputs['cape'],
                    plume=plumes, helmets=heads, chests=chests)
(W / f'{mode}_protected.json').write_text(json.dumps({
    'assets': assets, 'rigs': poses, 'source': rec,
    'helmet_graphs': gentle['helmet_graphs'], 'secondary_source_mode': 'head_turn'
}, indent=2) + '\n', encoding='utf8')
proof = {'status': 'Equivalent local inputs at 145 native phases; final half-phase contacts still required',
         'gentle_sha256': gentle['source']['scene_sha256'], 'rare_sha256': rec['scene_sha256'],
         'cloth_cache_sha256': sha(cloth_path('head_turn')),
         'cloth_front_y_m': cape_front, 'minimum_excluded_geometry_gap_m': .15,
         'native_phases': rows,
         'limits': 'Shared raw native cloth/plume samples, not a second simulation. No source action changes, interpolation equivalence or continuous contact claim.'}
(H / 'secondary_equivalence.json').write_text(json.dumps(proof, indent=2) + '\n', encoding='utf8')
shared = dict(setup)
shared.update(source=rec['scene'], source_sha256=rec['scene_sha256'],
              secondary_source_mode='head_turn', equivalence='secondary_equivalence.json')
(H / f'{mode}_setup_receipt.json').write_text(json.dumps(shared, indent=2) + '\n', encoding='utf8')
print('## R109 actual local collision and anchors equivalent; raw bake reusable', flush=True)
