"""Read actual front-leather outer edges; never change source geometry."""
import bpy,json,hashlib,sys,argparse
from pathlib import Path
from collections import Counter
ap=argparse.ArgumentParser();ap.add_argument('--inputs',type=Path,required=True);ap.add_argument('--out',type=Path,required=True)
a=ap.parse_args(sys.argv[sys.argv.index('--')+1:]);r=next(x for x in json.loads(a.inputs.read_text()) if x['kit']=='rest_javelin');p=Path(r['path'])
assert hashlib.sha256(p.read_bytes()).hexdigest()==r['sha256']
bpy.ops.wm.open_mainfile(filepath=str(p));o=bpy.data.objects['Vanguard_Kite_Shield'];m=o.data
edges=Counter(tuple(sorted(e)) for f in m.polygons if f.material_index==1 for e in f.edge_keys)
outer=[e for e,n in edges.items() if n==1];ids=sorted({i for e in outer for i in e});index={v:i for i,v in enumerate(ids)}
assert len(outer)==48 and len(ids)==48
a.out.write_text(json.dumps(dict(source=r,object=o.name,points=[list(m.vertices[i].co) for i in ids],edges=[[index[x],index[y]] for x,y in outer]),indent=2)+'\n')
assert hashlib.sha256(p.read_bytes()).hexdigest()==r['sha256']
