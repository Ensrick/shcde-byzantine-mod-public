"""Reduce wiggle in baked physics relative to unchanged native carry targets."""
from pathlib import Path
import numpy as np,json,hashlib,shutil
H=Path(__file__).resolve().parent
W=Path('D:/CodexScratch/shcde-byzantine-mod/cataphract/quiet_cloak_r51')
path=W/'native_physics_loop.npz'
shutil.copy2(path,W/'native_physics_seam_closed_before_damping.npz')
cache=np.load(path);target=np.load(W/'physics_input.npz')
settings=json.loads((H/'physics_settings.json').read_text())
name='Cataphract_Native_Cloth_Cloak_R1';q=cache[name][:-1].copy()
residual=q-target[name];mean=residual.mean(axis=0,keepdims=True)
filtered=residual.copy()
for _ in range(2):
    filtered=sum(weight*np.roll(filtered,shift,axis=0)
                 for shift,weight in [(-2,1/16),(-1,4/16),(0,6/16),(1,4/16),(2,1/16)])
result=target[name]+mean+.45*(filtered-mean)
pins=settings['cloak_protected_pin_indices'];result[:,pins]=q[:,pins]
delta=np.linalg.norm(result-q,axis=2)
assert delta.max()<.10,('Excessive damping displacement',delta.max())
output={n:cache[n].copy() for n in cache.files}
output[name]=np.concatenate([result,result[:1]])
np.savez_compressed(path,**output)
closure=json.loads((H/'loop_closure.json').read_text())
closure['seam_closed_sha256_before_cloak_damping']=closure['loop_sha256']
closure['loop_sha256']=hashlib.sha256(path.read_bytes()).hexdigest()
closure['cloak_temporal_damping']={'method':'Two cyclic [1,4,6,4,1]/16 passes on native phase-relative residual; retain mean drape and 45% of filtered residual excursion. Original sewn roots unchanged.',
    'maximum_displacement_mm':float(delta.max()*1000),'protected_roots':len(pins),
    'post_bake_collision_pushout':False,'raw_solver_cache_unchanged':True}
closure['method']+=' Then explicit cloak-only temporal damping; full final visual/collision checks required.'
(H/'loop_closure.json').write_text(json.dumps(closure,indent=2))
print(json.dumps(closure['cloak_temporal_damping'],indent=2))
