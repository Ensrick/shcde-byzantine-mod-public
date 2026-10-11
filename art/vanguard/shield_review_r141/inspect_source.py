"""Read-only semantic surface audit before matching the two shield designs."""
import argparse, hashlib, importlib.util, json, sys
from pathlib import Path
import bpy

H=Path(__file__).resolve().parent;R=H.parents[2]
ap=argparse.ArgumentParser();ap.add_argument('--out',type=Path,required=True)
a=ap.parse_args(sys.argv[sys.argv.index('--')+1:]);a.out.mkdir(parents=True,exist_ok=True)
source=next(x for x in json.loads((H.parent/'spathion_r130/inputs.json').read_text()) if x['kit']=='rest_javelin')
assert hashlib.sha256(Path(source['path']).read_bytes()).hexdigest()==source['sha256']
bpy.ops.wm.open_mainfile(filepath=source['path'])
def module(name,path):
 s=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
def describe(o):
 data=o.data
 return {'name':o.name,'vertices':len(data.vertices),'polygons':len(data.polygons),
 'bounds':[[min(v.co[i] for v in data.vertices),max(v.co[i] for v in data.vertices)] for i in range(3)],
 'uvLayers':[u.name for u in data.uv_layers],
 'materials':[{'index':i,'name':m.name if m else None,'team':bool(m and m.get('team_colour')),
 'faces':sum(f.material_index==i for f in data.polygons),
 'normalY':[min((f.normal.y for f in data.polygons if f.material_index==i),default=0),max((f.normal.y for f in data.polygons if f.material_index==i),default=0)],
 'nodes':[{'name':n.name,'type':n.type,'image':n.image.name if n.type=='TEX_IMAGE' and n.image else None} for n in m.node_tree.nodes] if m and m.node_tree else []}
 for i,m in enumerate(data.materials)]}
carrier=bpy.data.objects['Vanguard_Kite_Shield'];kite=describe(carrier)
provider=module('_r141_triangle_current',H.parent/'game_ready_r138/triangle_patterns.py')
gear=provider.install('diagonal_white',carrier)
record={'source':source,'kite':kite,'triangle':{name:describe(ob) for name,ob in gear.objects.items() if ob.type=='MESH'},'sourcePreserved':hashlib.sha256(Path(source['path']).read_bytes()).hexdigest()==source['sha256']}
(a.out/'surfaces.json').write_text(json.dumps(record,indent=2)+'\n')
print(json.dumps({name:[{'index':r['index'],'name':r['name'],'faces':r['faces'],'normalY':r['normalY']} for r in ob['materials']] for name,ob in {'kite':kite,**record['triangle']}.items()},indent=2))
