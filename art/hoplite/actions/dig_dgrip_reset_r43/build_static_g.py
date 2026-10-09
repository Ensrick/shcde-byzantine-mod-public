"""Reference elbow guides and oblique support-shaft passage through the fist."""
from pathlib import Path
H=Path(__file__).resolve().parent
s=(H/'build_static_f.py').read_text(encoding='utf-8')
marker="\nexec(compile(base,str(H/'build_static_a.py'),'exec'))"
assert s.count(marker)==1
# Only alter the embedded final authoring execution (inside replacement string).
insert="""base=base.replace('fresh_end_grip_f','fresh_end_grip_g')
base=base.replace("(35,30,25)","(40,35,30)")
base=base.replace("Vector((.075,-.50,.01))","Vector((.12,-.65,.01))")
base=base.replace("{'elbow_below_shoulder':S.z-E.z-.03}","{'elbow_below_shoulder':S.z-E.z-.03,'outward_elbow':(E.x-S.x)*(1 if side=='l' else -1)+.025}")
base=base.replace("for pitch,sidepitch,toolroll in [(70,12,30),(70,12,-30),(70,12,45),(70,12,-45),(65,12,30),(65,12,-30),(70,18,30),(70,18,-30)]:","for pitch,sidepitch,toolroll in [(70,18,-30),(70,18,30),(65,18,-30),(65,18,30),(70,18,-45),(70,18,45),(65,12,-30),(65,12,30)]:")
base=base.replace("Rh=Matrix((fd,rd,nd)).transposed()@Matrix((f,r,n)).transposed().inverted()","channel=(r+f*.577350269).normalized() if s=='l' else r; cf=(f-channel*f.dot(channel)).normalized(); cn=cf.cross(channel) if s=='l' else channel.cross(cf); Rh=Matrix((fd,rd,nd)).transposed()@Matrix((cf,channel,cn)).transposed().inverted()")
exec(compile(base,str(H/'build_static_a.py'),'exec'))"""
s=s.replace(marker,'\n'+insert,1)
exec(compile(s,str(H/'build_static_f.py'),'exec'))
