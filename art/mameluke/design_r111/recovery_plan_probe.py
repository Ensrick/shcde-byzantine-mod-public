from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from core import *
src=read('design_r111/scale_articulated_cuff_receipt.json');bpy.ops.wm.open_mainfile(filepath=src['scene']);p=json.loads(bpy.context.scene['Mameluke_R111_presets'])['scale_lance_medium'];activate(p);r=bpy.data.objects[a.ACTOR]
native=read('design_r111/native_control_projection.json')['lance_medium']
with np.load(native['cache']) as q:source=q['euler'].copy()
def envelope(f):
    if f<=71 or f>=101:return 0.
    if f<81:t=(f-71)/10;return t*t*(3-2*t)
    if f<=96:return 1.
    t=(101-f)/5;return t*t*(3-2*t)
plans=[{'twist':4.,'bend':2.,'switch_lo':37.,'switch_hi':42.,'constant_bend':False},{'twist':4.,'bend':2.,'switch_lo':37.,'switch_hi':42.,'constant_bend':True},{'twist':5.,'bend':3.,'switch_lo':37.,'switch_hi':43.,'constant_bend':True},{'twist':6.,'bend':4.,'switch_lo':37.,'switch_hi':43.,'constant_bend':True}]
results=[]
for plan in plans:
    rows=[];failures=[]
    for f in np.arange(71,101.01,.5):
        a.frame(float(f));i=int(round((f-1)*2))
        for j,n in enumerate(CTRL):r.pose.bones[n].rotation_euler=source[i,j]
        roll=math.degrees(source[i,2,1]);blend=float(np.clip((plan['switch_hi']-roll)/(plan['switch_hi']-plan['switch_lo']),0,1));blend=blend*blend*(3-2*blend);e=envelope(f)
        r.pose.bones[CTRL[2]].rotation_euler.y-=math.radians(plan['twist']*blend*e)
        r.pose.bones[CTRL[3]].rotation_euler.z-=math.radians(plan['bend']*(1 if plan['constant_bend'] else 1-blend)*e)
        bpy.context.view_layer.update();limits(r);w=old.weapon_contacts('lance');c=old.cuff_contacts({metal(p):cuff_scope(p)[metal(p)]});row={'frame':float(f),'roll_blend':blend,'weapon':w,'cuff':c};rows.append(row)
        if w['unintended_crossings'] or c[metal(p)]['exposed_hand_crossings']:failures.append(row)
    result={'plan':plan,'rows':rows,'failures':failures};results.append(result);write('scale_recovery_plan_probe.json',results);print('## source-aware recovery plan',plan,'failed phases',[(v['frame'],v['weapon']['unintended_crossings'],v['cuff'][metal(p)]['exposed_hand_crossings']) for v in failures],flush=True)
    if not failures:break
