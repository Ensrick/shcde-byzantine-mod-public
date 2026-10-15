"""Compact comparison hashes; retain the original complete snapshot as evidence."""
import json, hashlib
from common import O, write
source = json.loads((O / 'protected_assets.json').read_text())
def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(',', ':')).encode()).hexdigest()
result = {s: {n: digest(v) for n, v in source[s].items()}
          for s in ['meshes', 'materials', 'images', 'object_hierarchy']}
result['rig'] = digest(source['rig'])
write('protected_assets_hashes.json', result)
print('ASSET_BASELINE_HASHED', {s: len(result[s]) for s in ['meshes', 'materials', 'images']})
