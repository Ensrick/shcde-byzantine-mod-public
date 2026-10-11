"""Freeze a local donor-cover fit from actual original-arm and donor geometry.

Read-only NumPy plan: no Blender/model edits. All source coordinates and weights
remain frozen; this declares exact co-only changes before the native recipe.
"""
import hashlib
import json
import sys
from pathlib import Path
import numpy as np

SOURCE_SHA = '6257c32855b2f5b8ddc4f5329e38a24316e66ee1a600fd2b4bf032b50b7a2112'
BASE = Path('C:/CodexArtBackups/lord-varangian/elbow_fit_r32/baseline_v1')
OUT = Path(sys.argv[1]); OUT.mkdir(parents=True, exist_ok=False)
metadata = json.loads((BASE / 'baseline.json').read_text())
receipt = json.loads((BASE / 'receipt.json').read_text())
assert metadata['source_sha256'] == SOURCE_SHA
for filename in ['baseline.json', 'motion.npz']:
    assert hashlib.sha256((BASE / filename).read_bytes()).hexdigest() == receipt['files'][filename]
source_arm = np.asarray(metadata['objects']['Lord_R26_Original_Quaternius_Arms']['state']['co'])

def smooth(x):
    x = np.clip(x, 0., 1.)
    return x*x*(3.-2.*x)

plan = {'status': 'FROZEN PROPOSED LOCAL CO-ONLY PLAN; NOT FIT ACCEPTANCE',
        'source_sha256': SOURCE_SHA, 'baseline': str(BASE), 'objects': {},
        'scope': 'Existing lower donor cover coordinates only. No new geometry, topology, material, weight, rig, glove, fist, cuff, upper scale or R31 waist edits.',
        'reason': 'Measured transverse donor sleeve miscenter near the protected elbow, plus visually recessed inner cuff join. Translate the existing local elbow cover toward the original source-arm section center, preserving donor shape and fading to unchanged seam/cuff rings.',
        'source_geometry_not_rig_quality': True}
predictions = {}
motion = np.load(BASE / 'motion.npz')
for si, side in enumerate(['l', 'r']):
    name = 'Lord_R30_Scale_lower_' + side
    obj = metadata['objects'][name]
    raw = np.asarray(obj['state']['co'])
    E = np.asarray(metadata['rest_heads_local'][si][1])
    W = np.asarray(metadata['rest_heads_local'][si][2])
    axis = (W - E) / np.linalg.norm(W-E)
    # Actual rest chain is transverse +/-X. The two orthogonal coordinates are
    # Y and Z projected to its radial plane, rather than world-axis scaling.
    radial_y = np.array([0., 1., 0.]); radial_y -= axis * np.dot(radial_y, axis)
    radial_y /= np.linalg.norm(radial_y)
    radial_z = np.cross(axis, radial_y)
    if radial_z[2] < 0.: radial_z *= -1.
    basis = np.vstack([radial_y, radial_z])
    along = (raw - E) @ axis
    source_along = (source_arm - E) @ axis
    # The exact same elbow plane slab is used on both real meshes. It excludes
    # Quaternius shoulder caps and all wrist/finger material by anatomy.
    slab = (along > -.02) & (along < .03)
    source_slab = (source_along > -.02) & (source_along < .03)
    assert slab.sum() > 12 and source_slab.sum() > 12
    donor_radial = (raw[slab] - E) @ basis.T
    source_radial = (source_arm[source_slab] - E) @ basis.T
    donor_center = (donor_radial.min(0) + donor_radial.max(0)) * .5
    source_center = (source_radial.min(0) + source_radial.max(0)) * .5
    delta = (source_center - donor_center) @ basis
    assert np.linalg.norm(delta) < .06, 'Unexpectedly broad correction'
    # The donor's actual next proximal and distal cross-section rows bracket
    # the visible elbow band. Complete cuff vertices >11.5cm remain unchanged.
    strength = smooth((along + .070) / .050) * (1. - smooth((along - .035) / .080))
    ids = np.flatnonzero(strength > 0.)
    assert 0 < len(ids) < len(raw)
    candidate = raw.copy()
    candidate[ids] = (raw[ids] + strength[ids, None] * delta).astype(np.float32).astype(float)
    source_ids = np.asarray(obj['source_id_attributes']['R30_original_source_vertex']) - 1
    plan['objects'][name] = {
        'allowed_fields': ['co'], 'vertex_ids': ids.tolist(),
        'persistent_source_vertex_ids': source_ids[ids].tolist(),
        'source_component': 7 if side == 'l' else 8,
        'before_co': raw[ids].tolist(), 'expected_co': candidate[ids].tolist(),
        'unchanged_weights': True, 'expected_preserve_volume': False,
        'along_m': along[ids].tolist(), 'transition_strength': strength[ids].tolist(),
        'center_slab_m': [-.02, .03], 'transition_extent_m': [-.070, .115],
        'peak_region_m': [-.020, .035],
        'radial_basis': basis.tolist(), 'original_arm_section_vertices': int(source_slab.sum()),
        'donor_section_vertices': int(slab.sum()), 'donor_section_center': donor_center.tolist(),
        'source_section_center': source_center.tolist(), 'radial_translation_m': delta.tolist(),
        'maximum_displacement_m': float(np.linalg.norm(candidate-raw, axis=1).max())}
    # Offline mathematical LBS check proves use of the actual unchanged chain
    # and supplies early geometric evidence. Native evaluated review remains
    # mandatory; this is not an acceptance replacement.
    weights = np.array([[v.get(n, 0.) for n in metadata['chain_bone_names'][si][:2]]
                        for v in obj['state']['weights']])
    for label, q in [('source', raw), ('proposed', candidate)]:
        # The arm rig/object mounting translates during the carry, so raw
        # vertices must use each phase's actual rig world mounting, not frame0.
        world = np.einsum('fij,vj->fvi', motion['rig_world_matrices'],
                          np.column_stack([q, np.ones(len(q))]))
        posed = sum(np.einsum('fij,fvj->fvi', motion['skin_matrices'][:, si, bi], world)
                     * weights[None, :, bi, None] for bi in range(2))[..., :3]
        if label == 'source':
            error = np.linalg.norm(posed - motion['world_' + str(obj['index'])], axis=2).max()
            assert error < 1e-6, (name, 'Analytic skin does not reproduce native', error)
            plan['objects'][name]['analytic_source_replay_max_error_m'] = float(error)
        predictions[name + '_' + label] = posed

(OUT / 'plan.json').write_text(json.dumps(plan, indent=2), encoding='utf-8')
np.savez_compressed(OUT / 'predicted_lower_world.npz', frames=motion['frames'], **predictions)
print('## frozen co-only plan', [(n, len(o['vertex_ids']), o['radial_translation_m'])
                               for n, o in plan['objects'].items()], flush=True)
