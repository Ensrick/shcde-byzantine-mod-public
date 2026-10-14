"""649 native phase current-arm interpolation check before native allocation.

Chest motion cancels from the paired transform. No quarter-source body/mace
geometry is inferred, and this is not actual saved rig/hand mesh acceptance.
"""
import os
os.environ['OPENBLAS_NUM_THREADS']='1';os.environ['OMP_NUM_THREADS']='1'
from pathlib import Path
import json,hashlib,sys,numpy as np
OWN=Path(__file__).resolve().parent;sys.path.insert(0,str(OWN.parent.parent/'existing_actions'))
from arm_model import ArmModel,euler
load=lambda p:json.loads(Path(p).read_text(encoding='utf-8-sig'))
WORK=Path('D:/CodexArtWork/Lord_Remaining_Actions_R39/inspection/death')
model=ArmModel(load('D:/CodexArtWork/Lord_Remaining_Actions_R39/inventory/INVENTORY.json'),load('C:/CodexArtBackups/lord-varangian/arm_reset_r26/reset_v5/reset.json'),load(OWN.parents[2]/'carry_skirt_r28/PROPOSED_REVIEW.json'))
p=np.load(WORK/'complete_plan_v4/PLAN.npz');rows=[];maximum=0.;worst=None
for frame in np.arange(0,324.01,.5):
    i=int(frame);j=min(i+1,324);v=(1-frame%1)*p['controls'][i]+(frame%1)*p['controls'][j]
    assert np.all(v>=model.lo) and np.all(v<=model.hi)
    cups=model.cups(v,model.armworld);relative=np.linalg.inv(cups['r'])@cups['l'];error=float(np.max(abs(relative-p['original_relative_grasp'])))
    required=bool(frame<=42)
    if required and error>maximum:maximum=error;worst=float(frame)
    rows.append(dict(native_frame=float(frame),source_phase=float(frame/2),required_paired_grip=required,paired_matrix_error=error,native_anatomical_bounds_preserved=True))
result=dict(status='PASS numeric649 arm interpolation' if maximum<2e-5 else 'FAIL numeric649 paired interpolation; native allocation not ready',native_frames=[0,324],native_fps=60,source_duration_s=5.4,phases=649,maximum_required_relative_matrix_error=maximum,worst_native_frame=worst,unchanged_native_grip_gate=2e-5,source_plan_sha256=hashlib.sha256((WORK/'complete_plan_v4/PLAN.npz').read_bytes()).hexdigest(),limitations='Scalar FK of linear Euler interpolation only. Does not prove original body key/Bezier retime, actual native constraints/fists/mesh enclosure, source-quarter body/world weapon, current equipped surfaces/floor, or native/saved/cloth/visual acceptance.')
(WORK/'CLOCK_649_ARM_CHECK.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8')
(WORK/'CLOCK_649_ARM_PHASES.jsonl').write_text('\n'.join(json.dumps(r) for r in rows)+'\n',encoding='utf-8')
print(json.dumps(result))
