"""Explicit extra-empty reporting and per-object durable contact continuation."""
import ast
import hashlib
import json
from pathlib import Path

OWN = Path(__file__).resolve().parent
PREVIOUS = OWN.parent / 'contact_probe_v2'
sha = lambda path: hashlib.sha256(Path(path).read_bytes()).hexdigest()
assert sha(PREVIOUS / 'probe.py') == 'd3f10744c72088f32a9ef00965b356d0b69de2872ab18d4dafb0aa30fa38105a'
text = (PREVIOUS / 'probe.py').read_text()
assert text.count("pattern_audit/contact_probe_v2") == 1
text = text.replace('pattern_audit/contact_probe_v2', 'pattern_audit/contact_probe_v3')
old = """        for name, (body, body_tri) in actual_bodies.items():
            cg.mesh_arrays(body, body_tri, name)
            pairs, broad = cg.bounded_crossings(cv[ct], body[body_tri])
"""
new = """        for name, (body, body_tri) in actual_bodies.items():
            if body.shape == (0, 3) and body_tri.shape == (0, 3):
                assert name not in baked, ('Required native anatomical target empty', name)
                row['targets'][name] = {'status': 'NOT CHECKED: empty evaluated original extra surface', 'vertices': 0, 'triangles': 0,
                                       'role': 'Additional actor ID hashed for preservation; not a physical worn surface or clearance pass'}
                write(OUT / f'FRAME_{frame}_PARTIAL.json', row)
                print('## R38 extra surface explicitly unsampleable', frame, name, flush=True)
                continue
            cg.mesh_arrays(body, body_tri, name)
            pairs, broad = cg.bounded_crossings(cv[ct], body[body_tri])
"""
assert text.count(old) == 1
text = text.replace(old, new)
text = text.replace("row['targets'][name] = {'pairs': len(pairs), 'broadphase_tested': broad,", "row['targets'][name] = {'status': 'ACTUALLY MEASURED', 'vertices': len(body), 'triangles': len(body_tri), 'pairs': len(pairs), 'broadphase_tested': broad,")
marker = "        tree = BVHTree.FromPolygons(cv.tolist(), ct.tolist(), all_triangles=True)"
replacement = """            write(OUT / f'FRAME_{frame}_PARTIAL.json', row)
            print('## R38 per-object contacts', frame, name, len(pairs),
                  [item['world_intersection_points_m'] for item in row['contacts'] if item['target'] == name][:6], flush=True)
        tree = BVHTree.FromPolygons(cv.tolist(), ct.tolist(), all_triangles=True)"""
assert text.count(marker) == 1
text = text.replace(marker, replacement)
ast.parse(text)
with (OWN / 'probe.py').open('x', encoding='utf-8', newline='\n') as output:
    output.write(text)
previous = json.loads((PREVIOUS / 'FREEZE.json').read_text())
assert all(sha(path) == expected for path, expected in previous['files_sha256'].items())
assert all(sha(path) == expected for path, expected in previous['inputs_sha256'].items())
files = dict(previous['files_sha256'])
files.update({str(OWN / 'probe.py'): sha(OWN / 'probe.py'), str(OWN / 'prepare.py'): sha(__file__)})
freeze = {'status': 'V3 FROZEN BEFORE FIVE-PHASE CONTACT DISPATCH; V2 EMPTY-EXTRA REFUSAL RETAINED',
          'files_sha256': files, 'inputs_sha256': previous['inputs_sha256'], 'frames': previous['frames'],
          'internal_work_budget_seconds': 90, 'external_startup_plus_work_cap_seconds': 600,
          'empty_extra_policy': 'Only actual zero-vertex/zero-triangle additional surface recorded NOT CHECKED; baked34 remain strictly nonempty; nonfinite remains refused',
          'per_object_durable_receipts': True, 'native_saves': 0, 'native_solves': 0, 'source_recaptures': 0}
with (OWN / 'FREEZE.json').open('x', encoding='utf-8', newline='\n') as output:
    output.write(json.dumps(freeze, indent=2) + '\n')
print(json.dumps({'probe_sha256': sha(OWN / 'probe.py'), 'freeze_sha256': sha(OWN / 'FREEZE.json')}, indent=2))
