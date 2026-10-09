"""Materialize a standalone native builder; no nested execution wrappers."""
import ast
from pathlib import Path
H=Path(__file__).resolve().parent
s=(H/'build_static_a.py').read_text(encoding='utf-8')
def change(old,new):
    global s
    assert s.count(old)==1,(old,s.count(old));s=s.replace(old,new)
d=ast.parse((H/'build_static_d.py').read_text(encoding='utf-8'))
block=next(n.value.value for n in d.body if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='new' for t in n.targets))
block=block.replace("cavity=Vector((0,.068,.018 if s=='l' else -.018))","observations=json.loads((H/'closed_hand_observations.json').read_bytes())[s]['finger_joints']\n                        cavity=Vector([sum(observations[f+'_0'+str(j)+'_'+s][p][i] for f in ('index','middle','ring','pinky') for j,p in ((1,'head'),(2,'head'),(3,'head'),(3,'tail')))/16 for i in range(3)])")
block=block.replace("Rh=Matrix((fd,rd,nd)).transposed()@Matrix((f,r,n)).transposed().inverted()","channel=Vector(json.loads((H/'closed_hand_observations.json').read_bytes())[s]['old_channel_local']).normalized() if s=='l' else r; cf=(f-channel*f.dot(channel)).normalized(); cn=cf.cross(channel) if s=='l' else channel.cross(cf); Rh=Matrix((fd,rd,nd)).transposed()@Matrix((cf,channel,cn)).transposed().inverted()")
change("Q=Matrix.Rotation(math.radians(orbit),4,'X' if s=='r' else 'Z');G=Q@Gbase[s]\n                        if s=='l':G.translation.z=station",block)
change("P.z=.80;P.y=.015","P.z=.84;P.y=.015")
change('scale=1.20/(hi-lo)','scale=1.12/(hi-lo)')
change("Vector((.075,-.34,.01))","Vector((.12,-.54,.01))")
change("solver=NativeBothArmSolver(rig,json.loads(KEY.read_bytes()))","solver=NativeBothArmSolver(rig,json.loads(KEY.read_bytes()),clearance=lambda side,S,E,Wr:{'elbow_below_shoulder':S.z-E.z-.03,'outward_elbow':(E.x-S.x)*(1 if side=='l' else -1)+.025})")
change("legs={s:plant(s) for s in 'lr'}","legs={s:plant(s) for s in 'lr'}; M=W@pb['spine_03'].matrix; R=Matrix.Rotation(math.radians(20),3,'Y')@M.to_3x3(); B=R.to_4x4(); B.translation=M.translation; assign('spine_03',B)")
change('(30,35,25)','(35,)')
change('for pitch,sidepitch in [(70,12),(65,12),(75,12),(70,18)]:','for pitch,sidepitch,toolroll in [(65,12,-30)]:')
change('R=Matrix((tx,ty,d)).transposed()',"R=Matrix((tx,ty,d)).transposed()@Matrix.Rotation(math.radians(toolroll),3,'Z')")
change('(.32,.28,.36)','(.20,)')
change('(0,30,-30,60,-60,90,-90,120,-120,150,-150,180)','tuple(range(0,360,15))')
change("row={'lean':lean,","row={'toolroll':toolroll,'lean':lean,")
change("except ArmFitError as e:row['refusals'].append({'side':s,'orbit':orbit,'reason':str(e)})","""except ArmFitError as e:
                            refuse={'side':s,'orbit':orbit,'reason':str(e),'S':list(S),'W':list(Mh.translation)};row['refusals'].append(refuse)
                            if s=='l':
                                try:
                                    E,fit,fine=select_static_fine(solver,s,Mh,guide);refuse['fine']=fine
                                    if E is not None:
                                        solver.apply(s,Mh,E);row['arms'][s]={'fit':fit,'orbit':orbit,'S':list(S),'E':list(E),'W':list(Mh.translation),'palm_z':palm};declared[s]=G;found=True;break
                                except ArmFitError as err:refuse['fine_error']=str(err)""")
s=s.replace('fresh_end_grip_a','fresh_end_grip_k')
compile(s,str(H/'build_static_k.py'),'exec')
(H/'build_static_k.py').write_text(s,encoding='utf-8')
print('Standalone native builder written')
