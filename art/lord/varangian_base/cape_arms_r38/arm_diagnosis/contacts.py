"""Actual saved walk neighbors: crossing diagnostics, not visible-clip acceptance."""
import hashlib
import importlib.util
import json
from pathlib import Path
import numpy as np

OWN = Path(__file__).resolve().parent
REPO = OWN.parents[4]
ROOT = Path('D:/CodexArtWork/Lord_Cape_Arms_R38/arm_diagnosis')
HELPER = REPO / 'art/lord/varangian_base/elbow_fit_r32/audit_join/triangle_contact.py'
HELPER_SHA = '0142136f0e867853428cf5bdf7866972186618986555d548e65b170e3ce6d1bd'
def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def load(key):
    root = ROOT / ('capture_' + key + '_v1')
    report = json.loads((root / 'capture.json').read_text())
    assert sha(root / 'motion.npz') == report['motion_sha256']
    return report, np.load(root / 'motion.npz', allow_pickle=False)

def main():
    assert sha(HELPER) == HELPER_SHA
    spec = importlib.util.spec_from_file_location('r38_contact', HELPER)
    helper = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(helper)
    meta, data = load('r37')
    baseline, base = load('r34')
    out = ROOT / 'contacts_v1'
    out.mkdir(parents=True, exist_ok=False)
    exact = {}
    for name, row in meta['objects'].items():
        i, j = row['index'], baseline['objects'][name]['index']
        equal = all(np.array_equal(data[f'{key}_{i}'], base[f'{key}_{j}'])
                    for key in ('world', 'tri', 'polygon', 'material'))
        assert equal, ('R34/R37 actual arm changed', name)
        exact[name] = {'all_121_world_vertices_triangles_polygons_material_ids_exact': equal,
                       'vertices': data[f'world_{i}'].shape[1], 'triangles': len(data[f'tri_{i}'])}
    pairs = []
    for side in ('l', 'r'):
        shoulder, upper, lower = [f'Lord_R30_Scale_{r}_{side}' for r in ('shoulder', 'upper', 'lower')]
        proximal = f'Lord_R30_Proximal_Shoulder_Underlay_{side}'
        elbow = f'Lord_R32_Elbow_Underlay_{side}'
        bracer = f'Lord_R26_Rigid_Bracer_{side}'
        pairs += [(shoulder, upper), (shoulder, proximal), (upper, lower),
                  (upper, proximal), (upper, elbow), (lower, elbow), (lower, bracer),
                  (elbow, bracer)]
        for name in (shoulder, upper, lower, proximal, elbow, bracer):
            pairs += [(name, 'Lord_R14_Lamellar_Torso'), (name, 'Male_Peasant_Body')]
    summary, rows = {}, []
    for name_a, name_b in pairs:
        ia = meta['objects'][name_a]['index']; ib = meta['objects'][name_b]['index']
        A = data[f'world_{ia}'][:, data[f'tri_{ia}']]
        B = data[f'world_{ib}'][:, data[f'tri_{ib}']]
        pair_name = name_a + ' / ' + name_b
        firsts, uniques, counts, maximum = {}, set(), [], (-1, None)
        for index, frame in enumerate(data['frames']):
            contact, broad = helper.crossings(A[index], B[index])
            counts.append(len(contact)); uniques.update(contact)
            if len(contact) > maximum[0]: maximum = (len(contact), int(frame))
            firsts[int(frame)] = sorted(contact)[:20] if len(contact) else []
            rows.append({'pair': pair_name, 'frame': int(frame), 'inclusive_pairs': len(contact),
                         'broadphase_pairs': broad})
        top_frame = maximum[1]
        top_index = int(top_frame) - 240
        actual, _ = helper.crossings(A[top_index], B[top_index])
        summary[pair_name] = {'maximum_inclusive_contact_pairs': maximum[0],
            'maximum_phase': top_frame, 'phases_with_contacts': sum(c > 0 for c in counts),
            'min_pairs': min(counts), 'max_pairs': max(counts), 'unique_triangle_pairs': len(uniques),
            'maximum_example_pairs': [
                {'a_native_triangle': i, 'a_polygon': int(data[f'polygon_{ia}'][i]),
                 'a_native_vertex_ids': data[f'tri_{ia}'][i].tolist(),
                 'b_native_triangle': j, 'b_polygon': int(data[f'polygon_{ib}'][j]),
                 'b_native_vertex_ids': data[f'tri_{ib}'][j].tolist()}
                for i,j in sorted(actual)[:20]]}
        print('## R38 arm neighbor', pair_name, maximum[0], top_frame, flush=True)
    report = {'status': 'EXACT R34/R37 SAVED ARM PATHS; ACTUAL CONTACT DIAGNOSTICS; VISIBLE CLIP VERDICT PENDING',
              'source_sha256': meta['source_sha256'], 'r34_sha256': baseline['source_sha256'],
              'recipe_sha256': sha(__file__), 'helper_sha256': HELPER_SHA,
              'captures': {'r37': sha(ROOT / 'capture_r37_v1/capture.json'),
                           'r34': sha(ROOT / 'capture_r34_v1/capture.json')},
              'phases': 121, 'source_arm_identity': exact, 'summary': summary,
              'limits': 'Nonempty actual evaluated neighbor triangles; conservative broadphase then two-sided inclusive edge/face tests. Tangency/endpoints count; coplanar/closed-volume containment and between-sample events not proved. Intended garment laps must be classified with actual visible geometry. Cape is excluded from this arm-only diagnosis. No zero-contact global verdict, source save, cloth solve or model change.'}
    (out/'contacts.json').write_text(json.dumps(report, indent=2), encoding='utf-8')
    (out/'records.jsonl').write_text(''.join(json.dumps(r)+'\n' for r in rows), encoding='utf-8')
    print('## R38 completed contacts', out, flush=True)

if __name__ == '__main__': main()
