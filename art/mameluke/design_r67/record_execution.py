"""Preserve receipt truth when source text changes after Python parsed it."""
from pathlib import Path
import hashlib,json
H=Path(__file__).resolve().parent
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
r=H/'medium';receipt=json.loads((r/'bake_receipt.json').read_text())
assert receipt['save_reopen_verified'] and receipt['matrix_samples']==201 and receipt['geometry_samples']==201
assert not (r/'geometry_backend_comparison.json').exists()
baseline=H/'performance_baseline/bake_before_bulk.py.txt'
out=dict(action='medium_lance_thrust',scene_sha256=receipt['sha256'],
    original_recipe=str(baseline),original_recipe_sha256=sha(baseline),
    on_disk_recipe_sha256=sha(H/'bake.py'),
    evidence='Completed all201 saved geometry samples without the bulk-backend branch marker. Entry was launched before the source addition; preserved pre-addition recipe matches this executed branch.',
    receipt_hash_scope='bake_receipt.bake_sha256 is the on-disk source hash at report time, not an execution snapshot. Receipt is preserved unchanged.',
    geometry_backend='original scalar evaluated mesh extraction',
    animation_mesh_and_check_gates_changed=False,
    exact_compiled_bytecode_hash_captured=False,installed=False)
(r/'execution_metadata.json').write_text(json.dumps(out,indent=2),encoding='utf-8')
print(json.dumps(out,indent=2))
