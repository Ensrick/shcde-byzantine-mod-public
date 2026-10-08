"""Native current-look preview of the complete continuously retimed source.

R70 remains immutable. Only the horizontal action/time grid changes in memory;
its original pose checks, masks, shadow, materials and eight cameras still run.
"""
import bpy
from pathlib import Path
HERE=Path(__file__).resolve().parent;UNIT=HERE.parents[1]
path=UNIT/'game_ready_r70/render.py';code=path.read_text()
for old,new in (("'chop':64,'sweep':88","'chop':64,'sweep':64"),
                ("count=64 if block=='chop' else 88","count=64"),
                ("'sweep':(88,14848)","'sweep':(64,14848)")):
    assert code.count(old)==1,(old,code.count(old));code=code.replace(old,new)
needle='        self.reference={}\n'
assert code.count(needle)==1
code=code.replace(needle,"""        if block=='sweep':
            self.source=Path('D:/CodexArtReviews/sentinel_axe_acceleration_r71/Sentinel_Accelerating_Horizontal_R71.blend')
            self.action=m.append_action(self.sen,self.source,'Sentinel_Accelerating_Horizontal_R71');self.source_sha=m.sha(self.source)
"""+needle)
namespace={'__file__':str(path),'__name__':'__main__'}
exec(compile(code,str(path),'exec'),namespace)
