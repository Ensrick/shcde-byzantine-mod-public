"""Actual RED/GREEN native pelvis-frame diagnosis, with unchanged source."""
import sys
from pathlib import Path

sys.path.insert(0,str(Path(__file__).resolve().parent))
from common_r17 import *

scene,rig=open_source()
hips=rig.pose.bones[P+'Hips']
original=hips.location.copy()
before=fit.position(rig,hips)
hips.location.z-=.28
fit.update()
wrong=fit.position(rig,hips)-before
hips.location=original+pelvis_local_shift(rig,(0,0,-.28))
fit.update()
correct=fit.position(rig,hips)-before
error=(correct-Vector((0,0,-.28))).length
assert (wrong-Vector((0,0,-.28))).length>.1 and error<2e-5
dump(ROOT/'pelvis_frame_regression.json',dict(source_sha256=SOURCE_SHA,
    expected_world=[0,0,-.28],old_actual_world=list(wrong),new_actual_world=list(correct),
    old_error_m=(wrong-Vector((0,0,-.28))).length,new_error_m=error,
    root_cause='Pose-bone translation is in rest/parent bone frame, not armature-object axes.',
    source_unchanged=sha(SOURCE)==SOURCE_SHA))
print('ACTUAL PELVIS FRAME RED/GREEN',wrong,correct,error,flush=True)
