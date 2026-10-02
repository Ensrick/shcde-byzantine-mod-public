"""One approved-downward-carry fitting before committing to a whole idle loop."""
import bpy,json,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent;sys.path.insert(0,str(HERE))
from hold_common import o,c,follow_body
source=str(bpy.data.filepath);follow_body(o.base)
pose,r=o.solve(o.pitch0,0,0,body=o.base,free_rear=True)
print('DOWNWARD HOLD',json.dumps(r),flush=True)
assert pose is not None and not any(r['contacts'].values()),r
assert r['actual_elevation']<-8.,r
out={'source':source,'body':{k:[list(q),list(l)] for k,(q,l) in pose.items()},'prop_basis':[list(x) for x in o.prop.matrix_basis],'report':r}
(HERE/'probe.json').write_text(json.dumps(out,indent=2),encoding='utf-8')
bpy.ops.wm.save_as_mainfile(filepath=str(HERE/'probe.blend'))
