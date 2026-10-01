"""Verify saved removal and exact remaining-object preservation."""
import json
import sys
from pathlib import Path
import bpy
sys.path.insert(0, str(Path(__file__).resolve().parent))
from build import sha, beard_variant, HERE, TARGET

manifest=json.loads((HERE/'manifest.json').read_text(encoding='utf-8'))
assert sha(Path(bpy.data.filepath)) == manifest['candidate_sha256']
assert sha(Path(manifest['source'])) == manifest['source_sha256']
assert TARGET not in bpy.data.objects
assert beard_variant.OBJECT in bpy.data.objects
assert 'Byzantine_Fitted_Helmet' in bpy.data.objects
digest=beard_variant.protected_digest(list(bpy.data.objects))
assert digest == manifest['protected_other_objects_sha256']
report={'candidate_sha256':manifest['candidate_sha256'], 'reopened':True,
        'removed_object_absent':True, 'remaining_objects_preserved':True,
        'remaining_objects_sha256':digest,
        'coverage':'Reopened saved model: standalone throat bib absent; every remaining object mesh, topology, weights, material bindings, visibility, world transform and rig pose match the approved helmet source. No motion edits or new full-action clearance audit.'}
(HERE/'audit.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
print('## Saved model verified: bib absent; all remaining object fingerprints match',flush=True)
