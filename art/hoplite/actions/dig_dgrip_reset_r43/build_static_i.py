"""Match the actual oblique closed-finger channel, not the knuckle width axis."""
from pathlib import Path
H=Path(__file__).resolve().parent
s=(H/'build_static_h.py').read_text(encoding='utf-8')
marker="exec(compile(base,str(H/'build_static_a.py'),'exec'))";assert s.count(marker)==2
prefix="\n"+marker;assert s.count(prefix)==1
insert="""base=base.replace('fresh_end_grip_h','fresh_end_grip_i')
base=base.replace("channel=(r+f*.577350269).normalized() if s=='l' else r","channel=Vector(json.loads((H/'closed_hand_observations.json').read_bytes())[s]['old_channel_local']).normalized() if s=='l' else r")
base=base.replace("(0,30,-30,45,-45,60,-60,75,-75,90,-90,120,-120,150,-150,180)","tuple(range(0,360,15))")
exec(compile(base,str(H/'build_static_a.py'),'exec'))"""
s=s.replace(prefix,'\n'+insert,1)
exec(compile(s,str(H/'build_static_h.py'),'exec'))
