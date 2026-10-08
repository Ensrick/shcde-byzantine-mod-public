import bpy,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'equipment_idle_r136'))
import propagate as g
for n in ('BR_Quiver','BR_Spear'):
 ob=bpy.data.objects[n];p=g.world(ob);print('## bounds',n,p.min(0).tolist(),p.max(0).tolist(),flush=True)
