"""Bounded read-only diagnosis of the failed cross-runtime pattern binding."""
import hashlib,io,json,sys,zlib
from pathlib import Path
import bpy,numpy as np
out=Path(sys.argv[-1]);plan=json.loads(out.with_name(out.name+'_PLAN.json').read_text())
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
assert sha(bpy.data.filepath)==plan['scene_sha256']
own=Path(__file__).resolve().parent;sys.path.insert(0,str(own/'cloth_adapter_v2'))
import case_common
c=case_common.install(Path(plan['case']))
actual=np.load(c.INPUT,allow_pickle=False);generated=np.load(io.BytesIO(c.R43_PATTERN_BYTES),allow_pickle=False)
rows={}
for key in actual.files:
    a,b=actual[key],generated[key]
    rows[key]=dict(equal=bool(np.array_equal(a,b)),shape=list(a.shape),dtype=str(a.dtype),
        maximum_absolute_difference=float(np.max(abs(a-b))) if a.dtype.kind in 'biufc' and a.size else None)
out.mkdir(parents=True,exist_ok=False)
record=dict(status='ACTUAL_NATIVE_BINDING_PROBE',scene_sha256=sha(bpy.data.filepath),
    actual_written_pattern_sha256=sha(c.INPUT),native_regenerated_pattern_sha256=c.INPUT_SHA,
    approved_cape_sha256=sha(c.APPROVED),expected_approved_cape_sha256=c.APPROVED_SHA,
    arrays=rows,numpy=np.__version__,zlib=zlib.ZLIB_RUNTIME_VERSION,source_saved=False,cloth_solved=False)
(out/'RESULTS.json').write_text(json.dumps(record,indent=2)+'\n')
print(json.dumps(record),flush=True)
