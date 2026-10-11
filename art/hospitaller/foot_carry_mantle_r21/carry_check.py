"""Same signed blade-direction regression on rejected and corrected actions."""
import argparse
import sys
from pathlib import Path
import bpy
from mathutils import Vector
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'combat_ready_slash_r17'))
from common_r17 import fit,frame,dump,sha,np

def measure(source):
    bpy.ops.wm.open_mainfile(filepath=str(source),load_ui=False,use_scripts=False)
    rig=bpy.data.objects['Templar']
    blade=bpy.data.objects['Foot R6 | Blade_low']
    xs=[v.co.x for v in blade.data.vertices]
    # The downloaded blade's physical point is its minimum local X end.
    tip=[v.co for v in blade.data.vertices if v.co.x<min(xs)+.02]
    root=[v.co for v in blade.data.vertices if v.co.x>max(xs)-.02]
    tip=sum(tip,Vector())/len(tip)
    root=sum(root,Vector())/len(root)
    rows=[]
    for f in np.arange(121,241.01,.5):
        frame(float(f))
        worldtip,worldroot=blade.matrix_world@tip,blade.matrix_world@root
        direction=(worldtip-worldroot).normalized()
        centre=fit.world(rig,rig.pose.bones['mixamorig:Spine2']).translation
        right=fit.world(rig,rig.pose.bones['mixamorig:RightArm']).translation-centre
        right.z=0
        right.normalize()
        rows.append(dict(frame=float(f),outward=direction.dot(right),up=direction.z,
            tip_on_sword_side=(worldtip-centre).dot(right),hand_on_sword_side=(fit.world(rig,rig.pose.bones['mixamorig:RightHand']).translation-centre).dot(right)))
    return dict(path=str(source),sha256=sha(source),samples=rows,
        minimum_outward=min(r['outward'] for r in rows),minimum_up=min(r['up'] for r in rows),
        minimum_tip_side=min(r['tip_on_sword_side'] for r in rows))

p=argparse.ArgumentParser()
p.add_argument('--baseline',type=Path,required=True)
p.add_argument('--candidate',type=Path,required=True)
p.add_argument('--out',type=Path,required=True)
a=p.parse_args(sys.argv[sys.argv.index('--')+1:])
baseline,candidate=measure(a.baseline),measure(a.candidate)
red=baseline['minimum_outward']<0
green=candidate['minimum_outward']>.1 and candidate['minimum_up']>.25 and candidate['minimum_tip_side']>.25
dump(a.out,dict(baseline=baseline,candidate=candidate,baseline_expected_failure=red,candidate_direction_pass=green,
    thresholds=dict(outward=.1,up=.25,tip_side=.25),limitation='Blade-side direction only; sockets, surfaces, motion, cloth and author review are separate.'))
assert red and green,(baseline['minimum_outward'],candidate['minimum_outward'],candidate['minimum_up'],candidate['minimum_tip_side'])
print('R21 SWORD-SIDE REGRESSION RED/GREEN',baseline['minimum_outward'],candidate['minimum_outward'],flush=True)
