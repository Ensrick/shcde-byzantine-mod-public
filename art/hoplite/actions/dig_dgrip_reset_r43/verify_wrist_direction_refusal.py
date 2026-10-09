"""Prove the asin wrist projection gap separately from the full native policy."""
import bpy,json,math,sys
from pathlib import Path
from mathutils import Matrix
H=Path(__file__).resolve().parent;A=H.parent
sys.path.insert(0,str(A/'dig_complete_r36_motion/reference'))
from native_both_arm_solver import wrist_decomp
from native_left_arm_solver import legacy
rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];pb=rig.pose.bones;W=rig.matrix_world
rows=[]
for s in 'lr':
    axes=legacy.hand_axes(rig,s)
    S,E,Wr=[(W@pb[n+'_'+s].matrix).translation for n in ('upperarm','lowerarm','hand')]
    R=(W@pb['hand_'+s].matrix).to_3x3();a=(Wr-E).normalized()
    for name,Rh in [('saved',R),('reversed_finger_axis',Matrix.Rotation(math.pi,3,R@axes[2])@R)]:
        dc=wrist_decomp(s,S,E,Wr,Rh,axes)
        dot=(Rh@axes[0]).normalized().dot(a)
        old_ellipse=(dc['extension']/25)**2+(dc['deviation_radial']/12)**2
        rows.append({'side':s,'case':name,'legacy_geometric_wrist':dc,'old_ellipse':old_ellipse,
                     'forward_dot':dot,'new_direction_accepted':dot>=math.cos(math.radians(30)),
                     'old_geometric_intervals_accept':abs(dc['supination'])<=65.001 and old_ellipse<=1.0001})
        assert (dot>=math.cos(math.radians(30)))==(name=='saved')
        assert abs(old_ellipse-((wrist_decomp(s,S,E,Wr,R,axes)['extension']/25)**2+(wrist_decomp(s,S,E,Wr,R,axes)['deviation_radial']/12)**2))<1e-4
report={'schema':'hoplite_r43_wrist_projection_refusal/1','passed':True,'scope':'Geometric wrist projection check only, not a claim that every frozen native guard accepts this mutated hand. No scene mutation/save.','rows':rows}
(H/'out/wrist_direction_refusal.json').write_text(json.dumps(report,indent=2)+'\n')
print('WRIST_DIRECTION_REFUSAL_PASS',json.dumps(rows))
