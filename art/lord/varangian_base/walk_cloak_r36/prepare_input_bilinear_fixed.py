"""Fresh fixed-diagonal input. Preserve former fitted grid and evidence."""
from pathlib import Path
import hashlib,json,sys
import numpy as np
root=Path('C:/CodexArtBackups/lord-varangian/walk_cloak_r36')
base=root/'input_bilinear_v1';out=Path(sys.argv[-1])
sha=lambda q:hashlib.sha256(Path(q).read_bytes()).hexdigest()
assert sha(base/'input.npz')=='07f65358650d365c91b73161e111fa4d855a00bcc0d4d1a43ee186e33682f864'
out.mkdir(parents=True,exist_ok=False)
with np.load(base/'input.npz',allow_pickle=False) as a:
    data={k:a[k].copy() for k in a.files}
f=data['faces'];data['triangles']=np.asarray([[q[0],q[1],q[2]] for q in f for unused in [0]] +
    [[q[0],q[2],q[3]] for q in f],dtype=np.int32)
# Blender's evaluated FIXED modifier emits the two halves per source polygon.
data['triangles']=np.asarray([t for q in f for t in ((q[0],q[1],q[2]),(q[0],q[2],q[3]))],dtype=np.int32)
np.savez_compressed(out/'input.npz',**data)
(out/'inventory.json').write_bytes((base/'inventory.json').read_bytes())
fit=json.loads((base/'fit.json').read_text())
fit.update(input_sha256=sha(out/'input.npz'),fixed_input_base_sha256=sha(base/'input.npz'),
           triangulation='Fixed corner0-to2 in simulation and playback',
           recipe_sha256=sha(__file__),status='FIXED INPUT; STRICT GATE PENDING')
(out/'fit.json').write_text(json.dumps(fit,indent=2))
print('Fixed triangles',data['triangles'].shape,'all positions/UVs/pins unchanged')
