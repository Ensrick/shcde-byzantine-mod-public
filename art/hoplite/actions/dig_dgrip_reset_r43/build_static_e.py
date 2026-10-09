"""Actual closed-finger loop centers; shorter tool and lower elbow guides."""
from pathlib import Path
H=Path(__file__).resolve().parent
s=(H/'build_static_d.py').read_text(encoding='utf-8')
# Execute the D authoring wrapper after bounded source edits. Keep A-D logs as
# refusal evidence; none supplies a fitted body or modified joint policy.
base=(H/'build_static_a.py').read_text(encoding='utf-8')
dstart=s.index('new="""')+len('new="""');dend=s.index('"""\ns=s.replace(old,new)',dstart);replacement=s[dstart:dend]
replacement=replacement.replace("cavity=Vector((0,.068,.018 if s=='l' else -.018))","observations=json.loads((H/'closed_hand_observations.json').read_bytes())[s]['finger_joints']\n                        cavity=Vector([sum(observations[f+'_0'+str(j)+'_'+s][p][i] for f in ('index','middle','ring','pinky') for j,p in ((1,'head'),(2,'head'),(3,'head'),(3,'tail')))/16 for i in range(3)])")
old="Q=Matrix.Rotation(math.radians(orbit),4,'X' if s=='r' else 'Z');G=Q@Gbase[s]\n                        if s=='l':G.translation.z=station"
assert base.count(old)==1;base=base.replace(old,replacement)
base=base.replace('fresh_end_grip_a','fresh_end_grip_e').replace('scale=1.20/(hi-lo)','scale=1.08/(hi-lo)').replace('(30,35,25)','(35,30,25)').replace('(.32,.28,.36)','(.20,.24,.28)').replace("Vector((.075,-.34,.01))","Vector((.075,-.50,.01))")
base=base.replace("solver=NativeBothArmSolver(rig,json.loads(KEY.read_bytes()))","solver=NativeBothArmSolver(rig,json.loads(KEY.read_bytes()),clearance=lambda side,S,E,Wr:{'elbow_below_shoulder':S.z-E.z-.03})")
base=base.replace("(0,30,-30,60,-60,90,-90,120,-120,150,-150,180)","(0,30,-30,45,-45,60,-60,75,-75,90,-90,120,-120,150,-150,180)")
exec(compile(base,str(H/'build_static_a.py'),'exec'))
