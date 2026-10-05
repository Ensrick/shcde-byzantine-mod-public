"""Measure actual secondary motion; keep visual acceptance separate."""
from pathlib import Path
import numpy as np,json
H=Path(__file__).resolve().parent
P=Path('D:/CodexScratch/shcde-byzantine-mod/cataphract/heavy_walk_r50')
W=P.parent/'quiet_cloak_r51'
old=np.load(P/'native_physics_loop.npz');new=np.load(W/'native_physics_loop.npz')
input_=np.load(W/'physics_input.npz')
report={}
for name in old.files:
    if 'Quarter_Armor' in name:
        assert np.array_equal(old[name],new[name]),('Barding changed',name)
        report[name]={'exact_protected_R50_coordinates':True};continue
    before=old[name][:-1];after=new[name][:-1]
    target=input_[name]
    def metric(q):
        residual=q-target
        speed=np.roll(residual,-1,axis=0)-residual
        acceleration=np.roll(residual,-1,axis=0)-2*residual+np.roll(residual,1,axis=0)
        return {'residual_step_rms_mm':float(np.sqrt(np.mean(np.sum(speed*speed,axis=2)))*1000),
                'residual_second_difference_rms_mm':float(np.sqrt(np.mean(np.sum(acceleration*acceleration,axis=2)))*1000),
                'residual_vertex_range_max_mm':float(np.linalg.norm(residual.max(axis=0)-residual.min(axis=0),axis=1).max()*1000)}
    report[name]={'before':metric(before),'after':metric(after)}
(H/'motion_comparison.json').write_text(json.dumps(report,indent=2))
print(json.dumps(report,indent=2))
