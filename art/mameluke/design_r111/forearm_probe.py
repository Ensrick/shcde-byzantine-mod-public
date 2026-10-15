from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from core import *
src=read('design_r111/scale_articulated_cuff_receipt.json');bpy.ops.wm.open_mainfile(filepath=src['scene']);p=json.loads(bpy.context.scene['Mameluke_R111_presets'])['scale_lance_medium'];activate(p);r=bpy.data.objects[a.ACTOR]
z=read('design_r111/native_control_projection.json')['lance_medium']
with np.load(z['cache']) as q:source=q['euler'].copy()
rows=[]
for delta in [-2.,2.,-4.,4.,-6.,6.,-8.,8.,-10.,10.,-12.,12.,-15.,15.]:
    observations=[]
    for f in [86,91,96]:
        a.frame(f)
        for j,n in enumerate(CTRL):r.pose.bones[n].rotation_euler=source[(f-1)*2,j]
        b=r.pose.bones[CTRL[2]];b.rotation_euler.y=min(math.radians(50),max(math.radians(-50),b.rotation_euler.y+math.radians(delta)));bpy.context.view_layer.update();limits(r)
        c=old.weapon_contacts('lance');observations.append({'frame':f,'weapon':c})
    rows.append({'forearm_roll_delta_deg':delta,'observations':observations});print('## actual forearm roll probe',delta,[z['weapon']['unintended_crossings'] for z in observations],flush=True)
write('scale_forearm_roll_probe.json',rows)
