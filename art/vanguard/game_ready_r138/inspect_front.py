"""Small isolated original-shield geometry probe; no actor/render/source writes."""
import json, sys, hashlib
from pathlib import Path
import bpy
H=Path(__file__).resolve().parent;R=H.parents[2]
sys.path.insert(0,str(H.parent/'game_ready_r135'));import resources
out=Path(sys.argv[sys.argv.index('--')+1]);resources.require(out.parent,minimum_commit=8*2**30,minimum_disk=2**30)
c=json.loads((R/'art/cataphract/shields/catalog.json').read_text());e=next(x for x in c['entries'] if x['key']=='long_kite/cross_bs_gold');p=R/e['library']
assert hashlib.sha256(p.read_bytes()).hexdigest()==e['library_sha256']
bpy.ops.wm.open_mainfile(filepath=str(p));assert len(bpy.data.objects)==3
b=bpy.data.objects[e['objects']['board']];paint=bpy.data.objects[e['objects']['paint']]
rows=[{'index':f.index,'n':list(f.normal),'center':list(f.center),'vertices':list(f.vertices)} for f in b.data.polygons if f.material_index==0]
out.write_text(json.dumps({'entry':e,'boardBasis':[list(x) for x in b.matrix_basis],'paintY':[(min(v.co.y for v in paint.data.vertices),max(v.co.y for v in paint.data.vertices))], 'faces':rows,'vertices':[list(v.co) for v in b.data.vertices]},indent=2)+'\n')
print('Front normal counts',sum(x['n'][1]<-.5 for x in rows),sum(x['n'][1]>.5 for x in rows),'paintY',min(v.co.y for v in paint.data.vertices),max(v.co.y for v in paint.data.vertices),flush=True)
