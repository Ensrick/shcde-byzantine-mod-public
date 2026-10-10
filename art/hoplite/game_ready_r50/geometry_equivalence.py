"""Verify frozen paint variants share geometry before reusing shadow preflight."""
import bpy, hashlib, json, struct, sys
from pathlib import Path
H=Path(__file__).resolve().parent;ROOT=H.parents[2]
data=json.loads((H/'inputs.json').read_bytes())
report={}
def floats(h,values):
    for row in values:h.update(struct.pack('<'+'d'*len(row),*row))
for pattern,entry in data['patterns'].items():
    source=ROOT/entry['scene'];assert hashlib.sha256(source.read_bytes()).hexdigest()==entry['sha256']
    bpy.ops.wm.open_mainfile(filepath=str(source))
    records={}
    for o in sorted(bpy.data.objects,key=lambda x:x.name):
        if o.type not in ('MESH','ARMATURE'):continue
        h=hashlib.sha256();h.update(str((o.type,o.parent.name if o.parent else None,o.parent_type,o.parent_bone)).encode())
        floats(h,list(o.matrix_basis));floats(h,list(o.matrix_parent_inverse))
        if o.type=='MESH':
            floats(h,[tuple(v.co) for v in o.data.vertices])
            h.update(str([tuple(p.vertices) for p in o.data.polygons]).encode())
            h.update(str([(g.name,g.index) for g in o.vertex_groups]).encode())
            h.update(str([[(g.group,g.weight) for g in v.groups] for v in o.data.vertices]).encode())
            h.update(str([(m.name,m.type,m.object.name if hasattr(m,'object') and m.object else None) for m in o.modifiers]).encode())
        else:
            for b in sorted(o.data.bones,key=lambda x:x.name):
                h.update(str((b.name,b.parent.name if b.parent else None)).encode());floats(h,list(b.matrix_local))
                floats(h,list(o.pose.bones[b.name].matrix_basis))
        records[o.name]=h.hexdigest()
    report[pattern]=records
base=report['scalloped_star']
differences={p:[n for n in set(base)|set(r) if r.get(n)!=base.get(n)] for p,r in report.items()}
result={'schema':'hoplite_r50_geometry_equivalence/1','passed':not any(differences.values()),'differences':differences,'geometry_sha256':report,'sources':data['patterns'],'scope':'rest geometry, mesh topology/weights, object mounts and armature rest bones; paint/material/UV differences permitted'}
out=Path(data['external_out'])/'geometry_equivalence.json';out.write_text(json.dumps(result,indent=2)+'\n')
print('GEOMETRY EQUIVALENCE',result['passed'],differences,flush=True)
assert result['passed'],differences
