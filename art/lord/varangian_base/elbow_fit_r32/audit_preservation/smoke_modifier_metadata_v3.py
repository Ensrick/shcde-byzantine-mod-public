"""Read-only full R31 source modifier RNA smoke; no model save or edits."""
import hashlib
import json
import sys
from pathlib import Path
import bpy

REPO = Path('C:/Users/danjo/source/repos/shcde-byzantine-mod')
OWN = REPO/'art/lord/varangian_base/elbow_fit_r32/audit_preservation'
sys.path.insert(0, str(OWN))
sys.path.insert(0, str(REPO/'art/lord/varangian_base/donor_arms_r30'))
sys.path.insert(0, str(REPO/'art/lord/varangian_base/skirt_restore_r29'))
import modifier_metadata_v3 as mm
import stable_signature as stable
from elbow_guard import exact, require

SOURCE = Path('C:/CodexArtBackups/lord-varangian/waist_connection_r31/fit_v2/Lord_R31_Flexible_Waist.blend')
SOURCE_SHA = '6257c32855b2f5b8ddc4f5329e38a24316e66ee1a600fd2b4bf032b50b7a2112'
out = Path(sys.argv[sys.argv.index('--') + 1])
require(not out.exists(), 'Preserve previous smoke output')
out.mkdir(parents=True)
sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
require(Path(bpy.data.filepath).resolve() == SOURCE.resolve(), 'Wrong source file loaded')
require(sha(SOURCE) == SOURCE_SHA, 'Source bytes do not match R31 authority')
helpers = {str(OWN/name): sha(OWN/name) for name in ['modifier_metadata_v3.py', 'smoke_modifier_metadata_v3.py', 'elbow_guard.py']}
bpy.context.scene.frame_set(240)
before = stable.signature()
snapshot = mm.capture()
require(exact(before, stable.signature()), 'Read-only serialization changed canonical source state')
require(sha(SOURCE) == SOURCE_SHA, 'Source bytes changed')
# Reopen the same immutable source, so process-local RNA pointers cannot be
# authority. Full canonical state and modifier snapshot must remain identical.
bpy.ops.wm.open_mainfile(filepath=str(SOURCE))
bpy.context.scene.frame_set(240)
require(exact(before, stable.signature()), 'Fresh reopen source canonical mismatch')
fresh = mm.capture()
mm.check(fresh, snapshot)
require(exact(before, stable.signature()), 'Second read-only serialization changed canonical state')
require(sha(SOURCE) == SOURCE_SHA, 'Source bytes changed after fresh reopen')
require(all(sha(Path(path)) == value for path, value in helpers.items()), 'Smoke helper bytes changed during run')

counts = {}
references = []
def walk(value, path):
    if isinstance(value, dict):
        if 'rna_back_reference' in value:
            references.append({'path': path, **value['rna_back_reference']})
        elif 'rna_type' in value:
            name = value['rna_type']
            counts[name] = counts.get(name, 0) + 1
        for key, child in value.items():
            walk(child, path + '/' + key)
    elif isinstance(value, list):
        for index, child in enumerate(value):
            walk(child, path + '/' + str(index))
walk(snapshot, '')
payload = out/'modifier_source.json'
payload.write_text(json.dumps(snapshot, indent=2), encoding='utf-8')
receipt = {'status': 'PASS COMPLETE SOURCE MODIFIER RNA SMOKE AND FRESH REOPEN',
           'source': str(SOURCE), 'source_sha256': SOURCE_SHA, 'frame': 240,
           'object_count': len(snapshot), 'modifier_count': sum(map(len, snapshot.values())),
           'rna_types': counts, 'back_reference_count': len(references), 'back_references': references,
           'snapshot_file': str(payload), 'snapshot_sha256': sha(payload),
           'helper_hashes': helpers, 'canonical_source_state': 'EXACT BEFORE/AFTER AND FRESH REOPEN',
           'modifier_snapshot_fresh_reopen': 'EXACT', 'source_bytes_after': sha(SOURCE),
           'native_saves': 0, 'native_model_edits': 0,
           'limits': 'Source-only serializer completeness; candidate preservation and241-phase motion require the fresh full saved audit.'}
(out/'receipt.json').write_text(json.dumps(receipt, indent=2), encoding='utf-8')
print('## MODIFIER SOURCE SMOKE PASS', receipt['modifier_count'], 'modifiers;', counts, 'backrefs', len(references))
