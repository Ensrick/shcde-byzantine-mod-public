"""Native old/bulk-coordinate equivalence fixture before faster full sampling."""
import bpy,sys,json
from pathlib import Path
from mathutils import Vector
sys.path.insert(0,str(Path(__file__).resolve().parent))
from common import *
from checks import geom as original,overlap
from fast_surface import geom as bulk
x=json.loads((S/'manifest.json').read_text());bpy.ops.wm.open_mainfile(filepath=x['candidate'],load_ui=False)
sc=bpy.context.scene;objects=[o for o in sc.objects if o.type=='MESH' and not o.hide_render]
error=0;rows=[]
for f in [0,30,72,102,144]:
    sc.frame_set(f);bpy.context.view_layer.update();old={o.name:original(o) for o in objects};new={o.name:bulk(o) for o in objects}
    for n,a in old.items():
        b=new[n]
        if a is None:assert b is None;continue
        assert len(a['v'])==len(b['v']) and [tuple(t) for t in a['t']]==[tuple(t) for t in b['t']]
        error=max(error,max((v-Vector(w)).length for v,w in zip(a['v'],b['v'])))
    for p in [x['axe'],x['loop']]:
        for n in old:
            if n==p:continue
            a=overlap(old[p],old[n]);b=overlap(new[p],new[n]);assert a==b,(f,p,n,a,b)
    rows.append(f)
record('surface_regression.json',dict(candidate_sha256=x['candidate_sha256'],frames=rows,meshes_per_frame=len(objects),max_coordinate_error_m=error,identical_triangle_membership=True,actual_overlap_counts_equal=True,passed=error<2e-6,limits='Five native fixture poses; no universal near-tangency floating-point guarantee.'))
assert error<2e-6;print('BULK_NATIVE_EQUIVALENCE',error,flush=True)
