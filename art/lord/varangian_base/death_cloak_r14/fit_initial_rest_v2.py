"""Versioned rest fitting: route the colliding mantle patch behind the arm.

V1 clears the clasp but leaves11 torso pairs. Only free mantle moves in3D;
all120 goals/lower cape and3cm displacement bound remain, no pose projection.
"""
from pathlib import Path
base=Path(__file__).with_name('fit_initial_rest_v1.py')
code=base.read_text();old='move=np.array(near)+np.array(normal)*.008-center'
assert code.count(old)==1
code=code.replace(old,"move=np.array([0,.002,0]) if name=='Male_Peasant_Body' else np.array(near)+np.array(normal)*.008-center")
exec(compile(code,str(base),'exec'),globals())
