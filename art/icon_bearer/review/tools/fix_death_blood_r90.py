"""R90 deaths: the blood pool shows AT phase 24 (the body stage keyed it one frame late, from floor(phase 24) + 1,
so the final sprite phase had none). Re-keys only the blood object's visibility on the saved LOCAL scene, saves it
under the same name (its blendcache folder is unchanged) and records the new hash in receipt.json."""
import bpy, json, math, hashlib, sys
from pathlib import Path
sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / 'art/icon_bearer'))
import ib_common as ib
OUT = Path(bpy.data.filepath).parent; rep = json.loads((OUT / 'receipt.json').read_text())
sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()
assert sha(bpy.data.filepath) == rep['candidate_sha256']
body = json.loads((OUT / 'body_receipt.json').read_text())
blood = bpy.data.objects[body['prefix'] + 'Blood']; f24 = int(math.floor(body['frames']['phase_frames'][-1]))
blood.animation_data_clear()
ib.b1.ac.write_keys(body['prefix'] + 'Blood_From_Phase24', blood, {('hide_render', 0): [1, 1.0, f24 - 1, 1.0, f24, 0.0],
                    ('hide_viewport', 0): [1, 1.0, f24 - 1, 1.0, f24, 0.0]}, interpolation='CONSTANT').use_fake_user = True
bpy.context.preferences.filepaths.save_version = 0
old = rep['candidate_sha256']
bpy.ops.wm.save_as_mainfile(filepath=bpy.data.filepath, compress=True)
rep['candidate_sha256'] = sha(bpy.data.filepath)
rep.setdefault('post_fixes', []).append({'fix': 'blood pool visible from phase 24 (frame %d)' % f24, 'before_sha256': old, 'after_sha256': rep['candidate_sha256']})
(OUT / 'receipt.json').write_text(json.dumps(rep, indent=1))
print('## blood fixed', f24, rep['candidate_sha256'], flush=True)
