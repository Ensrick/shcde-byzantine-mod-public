"""Couple crossbar roll to natural right forearm pronation; caps unchanged."""
from pathlib import Path
H=Path(__file__).resolve().parent
s=(H/'build_static_e.py').read_text(encoding='utf-8')
old="exec(compile(base,str(H/'build_static_a.py'),'exec'))"
assert s.count(old)==1
replacement="""base=base.replace('fresh_end_grip_e','fresh_end_grip_f')
base=base.replace('for pitch,sidepitch in [(70,12),(65,12),(75,12),(70,18)]:','for pitch,sidepitch,toolroll in [(70,12,30),(70,12,-30),(70,12,45),(70,12,-45),(65,12,30),(65,12,-30),(70,18,30),(70,18,-30)]:')
base=base.replace("R=Matrix((tx,ty,d)).transposed()","R=Matrix((tx,ty,d)).transposed()@Matrix.Rotation(math.radians(toolroll),3,'Z')")
base=base.replace("row={'lean':lean,","row={'toolroll':toolroll,'lean':lean,")
exec(compile(base,str(H/'build_static_a.py'),'exec'))"""
s=s.replace(old,replacement)
exec(compile(s,str(H/'build_static_e.py'),'exec'))
