"""Bounded rigid belt offset, scored on actual surfaces; no body edits."""
import bpy,sys,json
from pathlib import Path
from mathutils import Vector
sys.path.insert(0,str(Path(__file__).resolve().parent))
from common import *
from checks import geom,overlap
x=json.loads((S/'manifest.json').read_text());assert sha(x['candidate'])==x['candidate_sha256']
bpy.ops.wm.open_mainfile(filepath=x['candidate'],load_ui=False);sc=bpy.context.scene
axe=bpy.data.objects[x['axe']];loop=bpy.data.objects[x['loop']];susp=bpy.data.objects[x['suspension']]
body=[o for o in sc.objects if o.type=='MESH' and not o.hide_render and o not in [axe,loop,susp]]
cached=[]
for f in [0,9,18,27,36,45,54,63,72,81,90,99,108,117,126,135,144]:
    sc.frame_set(f);bpy.context.view_layer.update()
    cached.append((f,{o.name:geom(o) for o in body},{o.name:geom(o) for o in [axe,loop]},susp.matrix_world.to_3x3()@Vector((0,1,0))))
trials=[];selected=None
for d in [0,.01,.02,.03,.04,.05,.06,.07,.08]:
    issues=[]
    for f,bs,ps,axis in cached:
        for n,a in ps.items():
            v=[p+axis*d for p in a['v']]
            c=dict(v=v,t=a['t'],lo=[min(p[i] for p in v) for i in range(3)],hi=[max(p[i] for p in v) for i in range(3)],tree=None)
            for bn,b in bs.items():
                count=overlap(c,b)
                if count:issues.append(dict(frame=f,prop=n,body=bn,triangle_pairs=count))
    trials.append(dict(outward_m=d,issues=issues))
    print('BELT_OFFSET_TRIAL',d,len(issues),flush=True)
    if not issues:selected=d;break
record('fit_parameters.json',dict(source_candidate_sha256=x['candidate_sha256'],frame_samples=17,operation='Rigid carrier-local+Y outward offset; original body/cloak immutable',trials=trials,outward_m=selected,author_review='pending'))
assert selected is not None,'No fit within80mm; reassess carry instead of moving body'
