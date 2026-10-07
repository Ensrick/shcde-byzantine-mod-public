"""Screen fixed belt translations against actual saved visible surfaces."""
import argparse
import hashlib
import itertools
import json
from pathlib import Path
import sys
sys.dont_write_bytecode=True
import bpy
import numpy as np
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/'mounted_posture_r14'))
import fit

p=argparse.ArgumentParser()
p.add_argument('--scene',type=Path,required=True)
p.add_argument('--inspection',type=Path,required=True)
p.add_argument('--out',type=Path,required=True)
p.add_argument('--final-only',action='store_true',help='Exact seated crossings, not the coarse motion screen')
p.add_argument('--x-values',type=float,nargs='+')
p.add_argument('--y-values',type=float,nargs='+')
p.add_argument('--z-values',type=float,nargs='+')
a=p.parse_args(sys.argv[sys.argv.index('--')+1:])
inspection=json.loads(a.inspection.read_text())
assert hashlib.sha256(a.scene.read_bytes()).hexdigest()==inspection[1]['sha256']
relative=Matrix(inspection[0]['samples'][0]['hip_relative'])
bpy.ops.wm.open_mainfile(filepath=str(a.scene))
for o in bpy.context.scene.objects:
    o.hide_viewport=False;o.hide_set(False)
rig=bpy.data.objects['Templar']
sheath=bpy.data.objects['R21 | sheathed longsword carrier']
props=[sheath,*list(sheath.children)]
targets=[o for o in bpy.context.scene.objects if o.type=='MESH' and not o.hide_render and o not in props]
bpy.context.scene.frame_set(1)
local={}
for prop in props:
    pp,pf=fit.evaluated(prop)
    inv=sheath.matrix_world.inverted()
    local[prop.name]=(np.array([list(inv@v)+[1] for v in pp]),pf)
cache=[]
frames=(144,) if a.final_only else (1,12,24,36,48,60,72,83,96,108,120,132,144)
for f in frames:
    bpy.context.scene.frame_set(f)
    surfaces=[]
    for obj in targets:
        points,faces=fit.evaluated(obj)
        surfaces.append((obj.name,BVHTree.FromPolygons(points,faces,all_triangles=True),points,faces))
    hip=rig.matrix_world@rig.pose.bones['mixamorig:Hips'].matrix
    cache.append((f,hip,surfaces))
    print('CACHED',f,flush=True)
results=[]
ys=(-.06,0,.06,.13) if a.final_only else (-.27,-.14,0,.13)
zs=(-.24,-.12,0,.12,.24) if a.final_only else (-.36,-.24,-.12,0,.12)
xs=a.x_values or (.44,.55,.66,.77)
ys=a.y_values or ys
zs=a.z_values or zs
for offset in itertools.product(xs,ys,zs):
    matrix=relative.copy();matrix.translation+=Vector(offset)
    pairs=0;worst=0;seated=0;ground=10.0;body_crossings=0;exact=0;contacts={}
    for f,hip,targets in cache:
        transform=np.array(hip@matrix)
        count=0
        for name,(coords,faces) in local.items():
            points=(coords@transform.T)[:,:3]
            ground=min(ground,float(points[:,2].min()))
            tree=BVHTree.FromPolygons(points.tolist(),faces,all_triangles=True)
            for target_name,target,tp,tf in targets:
                candidates=tree.overlap(target)
                count+=len(candidates)
                if a.final_only and candidates:
                    hits=fit.crossings([Vector(p) for p in points],faces,tp,tf)
                    exact+=len(hits)
                    if hits:
                        contacts[name+' / '+target_name]=len(hits)
                    if target_name=='R21 | transfer body and dependent drape':
                        body_crossings+=len(hits)
        pairs+=count;worst=max(worst,count)
        if f==144:
            seated=count
    row=dict(offset=offset,bvh_candidates=pairs,worst_phase_candidates=worst,
        seated_candidates=seated,min_z_m=ground,offset_distance_native=Vector(offset).length,
        exact_crossings=exact if a.final_only else None,body_crossings=body_crossings if a.final_only else None,
        contacts=contacts if a.final_only else None)
    results.append(row)
    print('SCREEN',json.dumps(row),flush=True)
if a.final_only:
    results.sort(key=lambda r:(r['body_crossings']>0,r['exact_crossings'],r['offset_distance_native']))
else:
    results.sort(key=lambda r:(r['bvh_candidates'],r['offset_distance_native']))
a.out.write_text(json.dumps(dict(method=('Exact seated triangle crossings, no containment approval' if a.final_only
    else 'BVH triangle candidate screen, not an exact crossing/containment approval'),
    source_sha256=inspection[1]['sha256'],frames=frames,ranked=results),indent=2))
print('BEST',json.dumps(results[:8]),flush=True)
