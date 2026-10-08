"""Native current-look preview of the complete continuously retimed source.

R70 remains immutable. Only the horizontal action/time grid changes in memory;
its original pose checks, masks, shadow, materials and eight cameras still run.
"""
import bpy
from pathlib import Path
HERE=Path(__file__).resolve().parent;UNIT=HERE.parent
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
for a,b in (("'chop':(64,14336)","'chop':(64,28672)"),("'sweep':(64,14848)","'sweep':(64,29184)"),("'chop_to_sweep':(16,15552)","'chop_to_sweep':(16,29696)"),("'sweep_to_chop':(16,15680)","'sweep_to_chop':(16,29824)")):
    assert code.count(a)==1;code=code.replace(a,b)
# Reuse the approved native geometry/shadow cache by immutable reference.
# Avoid duplicating those files on volumes that do not support hard links.
needle="code=base.read_text(encoding='utf-8')\n"
patch='\n'.join([
    'code=code.replace('+repr("base=args.out.parent/'pattern_1'/'raw'/args.block")+','+repr("base=Path('D:/CodexArtReviews/sentinel_axe_acceleration_r71/pattern_1/raw')/args.block")+')',
    'start=code.index('+repr("        for path in list(base.glob('*.npz'))")+')',
    'end=code.index('+repr('        base_records=')+',start)',
    'code=code[:start]+'+repr("        for path in base.glob('*.npy'):shutil.copy2(path,out/path.name)\n")+'+code[end:]',
    'code=code.replace('+repr('        records.append(rec)')+','+repr("        if reuse:rec['shadow']=str(base/rec['shadow'])\n        records.append(rec)")+')',
])+'\n'
assert code.count(needle)==1;code=code.replace(needle,needle+patch)
namespace={'__file__':str(path),'__name__':'__main__'}
exec(compile(code,str(path),'exec'),namespace)
