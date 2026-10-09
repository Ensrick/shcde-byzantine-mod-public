"""Marker-guided shoulder asymmetry, raised hips and soft planted knees."""
from pathlib import Path
H=Path(__file__).resolve().parent
s=(H/'build_static_f.py').read_text(encoding='utf-8')
marker="\nexec(compile(base,str(H/'build_static_a.py'),'exec'))";assert s.count(marker)==1
insert="""base=base.replace('fresh_end_grip_f','fresh_end_grip_h')
base=base.replace("P.z=.80;P.y=.015","P.z=.84;P.y=.015")
base=base.replace("scale=1.08/(hi-lo)","scale=1.12/(hi-lo)")
base=base.replace("Vector((.075,-.50,.01))","Vector((.12,-.54,.01))")
base=base.replace("{'elbow_below_shoulder':S.z-E.z-.03}","{'elbow_below_shoulder':S.z-E.z-.03,'outward_elbow':(E.x-S.x)*(1 if side=='l' else -1)+.025}")
base=base.replace("legs={s:plant(s) for s in 'lr'}","legs={s:plant(s) for s in 'lr'}; M=W@pb['spine_03'].matrix; R=Matrix.Rotation(math.radians(20),3,'Y')@M.to_3x3(); B=R.to_4x4(); B.translation=M.translation; assign('spine_03',B)")
base=base.replace("Rh=Matrix((fd,rd,nd)).transposed()@Matrix((f,r,n)).transposed().inverted()","channel=(r+f*.577350269).normalized() if s=='l' else r; cf=(f-channel*f.dot(channel)).normalized(); cn=cf.cross(channel) if s=='l' else channel.cross(cf); Rh=Matrix((fd,rd,nd)).transposed()@Matrix((cf,channel,cn)).transposed().inverted()")
exec(compile(base,str(H/'build_static_a.py'),'exec'))"""
s=s.replace(marker,'\n'+insert,1)
exec(compile(s,str(H/'build_static_f.py'),'exec'))
