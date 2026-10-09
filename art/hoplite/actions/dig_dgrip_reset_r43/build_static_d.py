"""Fresh hand-axis sockets on crossbar and shaft, original fingers/caps."""
from pathlib import Path
H=Path(__file__).resolve().parent
s=(H/'build_static_a.py').read_text(encoding='utf-8')
s=s.replace('fresh_end_grip_a','fresh_end_grip_d')
s=s.replace("Vector((.075,-.34,.01))","Vector((.075,-.56,.01))")
old="Q=Matrix.Rotation(math.radians(orbit),4,'X' if s=='r' else 'Z');G=Q@Gbase[s]\n                        if s=='l':G.translation.z=station"
assert s.count(old)==1
new="""# New tool permits a NEW grasp calibration: closed finger anatomy,
                        # not an obsolete shaft socket. Radial hand axis follows
                        # crossbar (RIGHT) or shaft (LEFT); wrist tilt is fitted.
                        f,r,n=solver.axes[s]
                        q=math.radians(orbit)
                        if s=='r':
                            rd=Vector((1,0,0));fd=Vector((0,math.sin(q),math.cos(q)));nd=rd.cross(fd)
                        else:
                            rd=Vector((0,0,1));fd=Vector((math.cos(q),math.sin(q),0));nd=fd.cross(rd)
                        Rh=Matrix((fd,rd,nd)).transposed()@Matrix((f,r,n)).transposed().inverted()
                        G=Rh.to_4x4()
                        # Finger-loop center in hand-bone coordinates, derived
                        # from the unchanged source fingers; frozen for the take.
                        inv=(W@pb['hand_'+s].matrix).inverted()
                        cavity=Vector((0,.068,.018 if s=='l' else -.018))
                        center=Vector((0,0,0 if s=='r' else station))
                        G.translation=center-Rh@cavity"""
s=s.replace(old,new)
s=s.replace("(0,30,-30,60,-60,90,-90,120,-120,150,-150,180)","(0,30,-30,45,-45,60,-60,75,-75,90,-90,120,-120,150,-150,180)")
exec(compile(s,str(H/'build_static_a.py'),'exec'))
