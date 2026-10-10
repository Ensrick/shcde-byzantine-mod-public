"""Apply the measured free-fabric delta, preserving bitwise stored rest supports."""
from pathlib import Path
base=Path(__file__).with_name('native_self_clear_rest_v1.py');code=base.read_text()
old="data=np.load(self_fit/'rest_self_fit.npz');points=data['positions'].astype(np.float32)"
assert code.count(old)==1
code=code.replace(old,"data=np.load(self_fit/'rest_self_fit.npz');delta=(data['positions']-data['initial']).astype(np.float32);points=v+delta\n    assert np.array_equal(delta[data['fixed']],np.zeros((43,3),dtype=np.float32)) and not np.any(delta[1491:2580])")
old="actual,tri=gk.world_mesh(cloth);assert np.max(np.linalg.norm(actual-points,axis=1))<1e-7"
assert code.count(old)==1
code=code.replace(old,"actual,tri=gk.world_mesh(cloth);assert np.max(np.linalg.norm(actual-points,axis=1))<1e-6\n    assert np.max(np.linalg.norm(actual[np.array(pins)]-data['initial'][np.array(pins)],axis=1))<1e-7")
exec(compile(code,str(base),'exec'),globals())
