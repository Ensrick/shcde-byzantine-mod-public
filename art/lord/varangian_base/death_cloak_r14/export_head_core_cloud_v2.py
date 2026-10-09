"""Read-only source surfaces for an independently checked convex construction.

Retains failed V1 unchanged. Stops before V1's faulty BMesh hull construction.
No original object, pose, action or file is saved or changed.
"""
from pathlib import Path
import hashlib, sys
base = Path(__file__).with_name('preflight_true_head_core.py')
code = base.read_text()
assert code.count('bm=bmesh.new()') == 1
code = code.split('bm=bmesh.new()')[0]
exec(compile(code, str(base), 'exec'), globals())
directory = Path(sys.argv[-1])
assert not directory.exists()
directory.mkdir(parents=True)
np.savez_compressed(directory/'source_cloud.npz', cloud=cloud, matrices=np.array(matrices),
                    targets=np.array(targets), pins=np.array(pins), points=points,
                    used_source_indices=used)
(directory/'source_cloud.json').write_text(json.dumps(dict(
    source_sha256=hashlib.sha256(Path(bpy.data.filepath).read_bytes()).hexdigest(),
    script_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
    inherited_script_sha256=hashlib.sha256(base.read_bytes()).hexdigest(),
    samples=649, original_file_saved=False, physics=False,
    scope='Actual used head vertices, actual120 fixed goals and real Head matrices. No convexity or clearance claim.'),indent=2))
print('## Head source cloud exported',directory,flush=True)
