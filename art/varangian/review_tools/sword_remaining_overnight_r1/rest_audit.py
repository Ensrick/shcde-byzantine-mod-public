import bpy,sys,json,math
from pathlib import Path
sys.path.insert(0,str(Path(__file__).absolute().parent))
from common import *
from mathutils import Matrix
bpy.ops.wm.open_mainfile(filepath=str(GUARD),load_ui=False)
rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];src=json.loads((ROOT/'art/varangian/review/danish_ladder_climb_r2/vanguard_climb.json').read_text())
rows=[]
for b in rig.data.bones:
 s=Matrix(src['rest'][b.name]);rows.append(dict(bone=b.name,max_rest_difference=max(abs(x-y) for a,c in zip(b.matrix_local,s) for x,y in zip(a,c)),parent=b.parent.name if b.parent else None,donor_parent=src['parents'][b.name]))
record('rest_audit.json',rows)
print(json.dumps(sorted(rows,key=lambda r:r['max_rest_difference'],reverse=True)[:12],indent=1))
