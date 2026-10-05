"""Compare the canter's appearance with the author's R52 checkpoint."""
import bpy,json,hashlib,numpy as np,sys
from pathlib import Path
H=Path(__file__).resolve().parent;R=H.parents[3]
sys.path.insert(0,str(R/'art/cataphract/candidates/rear_trim_r7'));import common as c
old=json.loads((R/'art/cataphract/review/soft_cloth_r52/preview_scene.json').read_text(encoding='utf-8'))
new=json.loads((H/'preview_scene.json').read_text(encoding='utf-8'))
def uv_surface(ob):
    ob.data.calc_loop_triangles(); result={}
    for layer in ob.data.uv_layers:
        u=np.array([tuple(v.uv) for v in layer.data],dtype=np.float64)
        areas={}
        for tri in ob.data.loop_triangles:
            q=u[list(tri.loops)];a=abs(float(np.cross(q[1]-q[0],q[2]-q[0])))*.5
            k=str(ob.data.polygons[tri.polygon_index].material_index)
            areas[k]=areas.get(k,0.)+a
        result[layer.name]={'min':u.min(axis=0).tolist(),'max':u.max(axis=0).tolist(),'area_by_material':areas}
    return result

def signatures(path):
    bpy.ops.wm.open_mainfile(filepath=path);out={}
    for ob in bpy.context.scene.objects:
        if ob.type!='MESH' or ob.hide_render:continue
        dynamic=any(t in ob.name for t in ['Quarter_Armor','Cloak','Plume','Leather_Edges'])
        out[ob.name]={'materials':[c.material_hash(s.material) if s.material else None for s in ob.material_slots],
            'uv':hashlib.sha256(np.array([tuple(v.uv) for layer in ob.data.uv_layers for v in layer.data],dtype=np.float32).tobytes()).hexdigest(),
            'static_mesh':None if dynamic else c.mesh_hash(ob),'uv_surface':uv_surface(ob)}
    return out
assert c.sha(Path(old['scene']))==old['sha256'];assert c.sha(Path(new['scene']))==new['sha256']
a=signatures(old['scene']);b=signatures(new['scene'])
missing=sorted(set(a)-set(b));added=sorted(set(b)-set(a))
refined=['R50_Physics_Cataphract_R7_Hind_Quarter_Armor','R50_Physics_Cataphract_R6_Front_Quarter_Armor']
uv_checks={}
for n in refined:
 assert a[n]['uv_surface'].keys()==b[n]['uv_surface'].keys();uv_checks[n]={}
 for layer,x in a[n]['uv_surface'].items():
    y=b[n]['uv_surface'][layer];assert x['area_by_material'].keys()==y['area_by_material'].keys()
    error=max([max(abs(p-q) for p,q in zip(x[k],y[k])) for k in ['min','max']]+[abs(x['area_by_material'][k]-y['area_by_material'][k]) for k in x['area_by_material']])
    assert error<1e-5,('Refined sewn crown changed UV surface coverage',n,layer,error)
    uv_checks[n][layer]={'max_bound_or_material_area_difference':error,'array_sha_changed_for_documented_refinement':a[n]['uv']!=b[n]['uv']}
# Documented sewn crown refinement and fixed diagonals change loop arrays.
# UV-domain bounds and per-material coverage must still match exactly.
differences={n:{k:(a[n][k],b[n][k]) for k in ['materials','uv','static_mesh'] if a[n][k]!=b[n][k] and not (n in refined and k=='uv')} for n in set(a)&set(b)}
differences={n:v for n,v in differences.items() if v}
report={'source':old['scene'],'candidate':new['scene'],'compared_visible_meshes':len(set(a)&set(b)),
    'missing':missing,'added':added,'differences':differences,'refined_sewn_crown_uv_checks':uv_checks,
    'scope':'Effective shader hashes, UV arrays (refined/triangulated sewn crowns: UV-domain bounds and per-material areas), static non-garment mesh/weights compared with R52. Garment/edge coordinates may change for new native canter physics.'}
(H/'appearance_comparison.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
assert not missing and not added and not differences,report
print('## R53 appearance comparison passed',report['compared_visible_meshes'],flush=True)
