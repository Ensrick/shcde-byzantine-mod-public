"""Inspect the approved R63 equipment without changing sources."""
import sys,json
from pathlib import Path
import bpy
from mathutils import Matrix
HERE=Path(__file__).resolve().parent;sys.path.insert(0,str(HERE))
import shoot_outward_r63 as c
OUT=HERE.parents[1]/'review/bow_flex_r64';OUT.mkdir(parents=True,exist_ok=True)
s=c.old.setup();s['mount']=Matrix.Translation((0,-.055,0))@s['mount']
bow=s['stage'].kit['bow'];rb=c.base.warrior.rb
wood=set()
for poly in bow.data.polygons:
    if 'wood' in bow.data.materials[poly.material_index].name.lower():wood.update(poly.vertices)
meta=rb.data()['variants']['cavalry']
rows=json.loads((c.OUT/'fit_probe.json').read_text());phases=[]
for i,row in enumerate(rows):
    f=c.r62.restore(s,c.old.apply(s,i),row)
    n=f['bow_m'].inverted()@f['nock'];path,k=rb.string_path('cavalry',n)
    phases.append(dict(phase=i+1,nock=list(n),arrow=f['arrow'] is not None,string_length=sum((a-b).length for a,b in zip(path,path[1:]))))
out=dict(materials=[m.name for m in bow.data.materials],wood_vertices=len(wood),bounds=[[min(v.co[j] for v in bow.data.vertices),max(v.co[j] for v in bow.data.vertices)] for j in range(3)],meta=meta,phases=phases)
(OUT/'inventory.json').write_text(json.dumps(out,indent=2));print(json.dumps({k:v for k,v in out.items() if k!='meta'},indent=2))
