"""Fine analytic circle near the guarded 6cm lower-hand return witness."""
from pathlib import Path
H=Path(__file__).resolve().parent
src=(H/'out/neutral_workspace.py').read_text(encoding='utf-8')
src=src.replace("H=Path(__file__).resolve().parent.parent;", "H=Path(__file__).resolve().parent;")
src=src.replace('>38','>80').replace('<32','<75')
src=src.replace("deltas=[C+rho*(v*math.cos(i*math.tau/24)+w*math.sin(i*math.tau/24)) for i in range(24)]", "deltas=[C+rho*(v*math.cos(math.radians(deg))+w*math.sin(math.radians(deg))) for deg in (165,164,166,162,168,160,170,158,172)]")
begin=src.index("family(f0['l'],f0['r'],'both_exact_neutral_forearm')")
end=src.index('for p,digest in pins.items():',begin)
src=src[:begin]+'''
seed_tool=tool.copy();source_contacts={s:seed_tool.inverted()@Mh[s] for s in 'lr'}
for roll,slide in ((5,.06),(10,.06),(15,.06),(0,.06),(0,.055),(0,.065)):
 tool=seed_tool@Matrix.Rotation(math.radians(roll),4,'Z')
 bpy.data.objects['B3_Shovel'].matrix_world=tool
 Mh={s:tool@source_contacts[s] for s in 'lr'}
 Mh['l'].translation+=tool.to_3x3().col[2]*slide
 f0={s:(Mh[s].to_3x3()@solver.axes[s][0]).normalized() for s in 'lr'}
 family(f0['l'],f0['r'],'rigid_roll_'+str(roll)+'_blade_return_'+str(slide))
 if wins or time.monotonic()-t0>80:break
'''+src[end:]
src=src.replace("out=H/'out/neutral_workspace.json'","out=H/'out/return_fine_roll.json'")
src=src.replace("saved=H/'out/neutral_workspace.blend'","saved=H/'out/return_fine_roll.blend'")
exec(compile(src,str(Path(__file__)),'exec'))
