"""Bind the exact approved helper inside this native process, never globally.

Original __file__ is the legacy relative-asset anchor. Executed bytes and their
actual snapshot path are reported separately; the live shared file is not read.
Blender runs this --python entry before the existing frozen exporter entry.
"""
import hashlib
import json
from pathlib import Path
import sys
import types

O = Path(__file__).resolve().parent
R = O.parents[3]
record = json.loads((O / 'frozen/manifest.json').read_bytes())
name = 'b1_common'
assert name not in sys.modules, 'Frozen helper must bind before the exporter imports it'
snapshot = O / record['snapshot']
data = snapshot.read_bytes()
digest = hashlib.sha256(data).hexdigest()
assert digest == record['sha256'], 'Private approved helper changed'
module = types.ModuleType(name)
module.__file__ = str(R / record['logical_source'])
module.__frozen_source__ = str(snapshot)
module.__frozen_sha256__ = digest
sys.modules[name] = module
try:
    exec(compile(data, str(snapshot), 'exec'), module.__dict__)
except BaseException:
    sys.modules.pop(name, None)
    raise
def _refuse_unmanaged_review(*args, **kwargs):
    raise RuntimeError('R168 is a production export; old review rendering is disabled. Use a managed review destination and its storage checks.')
module.render_views = _refuse_unmanaged_review
print('[BR_R168] frozen-import module=b1_common sha256=' + digest + ' snapshot=' + str(snapshot) + ' assetAnchor=' + module.__file__, flush=True)

if '--r168-import-proof' in sys.argv:
    # Import the same transitive consumers as the actual frozen exporter.
    sys.path.insert(0, str(R / 'art/hoplite/sprites'))
    import render_sprites
    import b2_common
    assert render_sprites.b1 is module and b2_common.b1 is module
    assert module.ART == R / 'art' and module.ACTIONS == R / 'art/hoplite/actions'
    assert callable(render_sprites.setup_render) and callable(render_sprites.setup_lights)
    try:
        module.render_views()
    except RuntimeError as error:
        assert 'old review rendering is disabled' in str(error)
    else:
        raise AssertionError('Old unguarded review entry was not blocked')
    print('[BR_R168] PASS actual Blender transitive frozen binding and original asset roots; no scene opened or rendered', flush=True)
