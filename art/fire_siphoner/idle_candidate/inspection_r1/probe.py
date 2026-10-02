"""Check a few inspection endpoints before generating the complete new action."""
import bpy,json,sys
from pathlib import Path
from mathutils import Quaternion,Vector
HERE=Path(__file__).resolve().parent;sys.path.insert(0,str(HERE))
from motion import o,c,solve
data=json.loads((HERE/'body.json').read_text(encoding='utf-8'))
body={k:(Quaternion(q),Vector(l)) for k,(q,l) in data['poses'][60].items()}
reports=[]
# Endpoint-only orientation search: fit the whole arms without relaxing limits.
o.hand_rolls={'l':list(range(-72,9,4)),'r':list(range(-16,17,4))}
o.hand_cants={'l':[-32.,-24.,-16.,-8.,0.,8.],'r':[-24.,-16.,-8.,0.,8.,16.,24.]}
for label,lift,pitch,roll in [('gentle',.025,4.,4.),('moderate',.04,6.,6.),('larger',.055,8.,8.)]:
    pose,r=solve(61,body,lift,pitch,roll)
    valid=pose is not None and not any(r.get('contacts',{'missing':1}).values())
    reports.append({'option':label,'valid':valid,'report':r})
    print('INSPECTION PROBE',label,valid,json.dumps(r),flush=True)
    if valid:
        bpy.ops.wm.save_as_mainfile(filepath=str(HERE/f'probe_{label}.blend'))
(HERE/'probe.json').write_text(json.dumps(reports,indent=2),encoding='utf-8')
assert any(r['valid'] for r in reports),'No inspection endpoint passed'
