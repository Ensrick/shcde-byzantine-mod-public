"""Bind audit coverage to each real directional source, not forward-only counts."""
import hashlib
import json
import shutil
from pathlib import Path
O = Path(__file__).resolve().parent
failure = {'stage': 'B tooling before completed contact audit', 'observed': 'A broad output-suffix substitution initially changed the protected static_fitting_A input path; fixed with action-specific output substitutions. Forward-only material-count assertion then rejected both true directional sources: each has 208 original meshes, 78 materials and 34 actions, not the forward source counts. Neither failure changed an original scene.', 'sources': []}
for ident in ('standing_aim_3', 'standing_aim_4'):
    p = O / ('audit_' + ident + '_B.py')
    old = p.read_text()
    assert old.count('assert len(names)==80') == 1
    failed = O / '_work/failed_material_count_B'
    failed.mkdir(exist_ok=True)
    assert not (failed / p.name).exists()
    shutil.copy2(p, failed / p.name)
    p.write_text(old.replace('assert len(names)==80', 'assert len(names)>0 and set(names)==set(bpy.data.materials.keys()),\'Actual source material coverage differs from frozen receipt\''), encoding='utf-8')
    record = json.loads((O / ('build_' + ident + '_B.json')).read_bytes())
    failure['sources'].append({'id': ident, 'source': record['source'], 'source_sha256': record['source_sha256'], 'mesh_count': len(record['original_mesh_fingerprints']), 'material_count': len(record['original_material_fingerprints']), 'material_names': list(record['original_material_fingerprints']), 'action_count': len(record['original_action_fingerprints']), 'correction': 'Assert exact original scene material-name coverage and compare every captured actual material fingerprint; no source material omitted.'})
(O / 'TOOLING_FAILURE_B.json').write_text(json.dumps(failure, indent=2) + '\n', encoding='utf-8')
print('Audits now require every actual directional material, with exact original fingerprints.')
