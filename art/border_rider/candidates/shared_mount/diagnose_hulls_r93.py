"""R93 diagnosis only: are the R92 raw armour crossings a collider gap or tunnelling?

Open review/mantle_round_r92/_work/segmented/riding_full_cycles6.blend. For
every crossing pair between the raw cloth display and the armour display in the
final (display) cycle, test the armour triangle's centroid and the cloth
triangle's centroid against each enabled convex collision hull
(BR_R89_Closed_*) at that frame. An armour point outside every hull is a
collider coverage gap; a cloth point inside a hull is solver tunnelling.
Writes review/collar_clearance_r93/hull_diagnosis.json. No edits.
"""
import sys,json
from collections import Counter
from pathlib import Path
import bpy,numpy as np
from mathutils.bvhtree import BVHTree
HERE=Path(__file__).resolve().parent;sys.path.insert(0,str(HERE))
import mantle_motion_r89 as recipe
import refit_saved_mantle_r89 as refit
base=recipe.base
SRC=HERE.parents[1]/'review/mantle_round_r92'
OUT=HERE.parents[1]/'review/collar_clearance_r93'

def inside(planes,points):
    normals,offsets=planes
    return (points@normals.T-offsets[None,:]).max(axis=1)<=0

def main():
    OUT.mkdir(exist_ok=True)
    r=json.loads((SRC/'riding_shot_receipt.json').read_text())
    assert recipe.sha(bpy.data.filepath)==r['candidate_sha256']
    cloth=bpy.data.objects['BR_R89_Native_Cloth_Display'];armor=bpy.data.objects['BR_R89_Display_Warrior_Part_Upper']
    hulls=[o for o in bpy.data.objects if o.name.startswith('BR_R89_Closed_')];assert hulls
    names=[s.material.name if s.material else None for s in armor.material_slots]
    scene=bpy.context.scene;tally=Counter();by_material=Counter();gap_points=[];frames=[]
    for frame in range(r['start'],r['end']+1):
        scene.frame_set(frame);deps=bpy.context.evaluated_depsgraph_get()
        cco,ctr=base.hc.ac.world_mesh(cloth);aco,atr=base.hc.ac.world_mesh(armor)
        overlap=BVHTree.FromPolygons(cco.tolist(),ctr.tolist(),all_triangles=True).overlap(
            BVHTree.FromPolygons(aco.tolist(),atr.tolist(),all_triangles=True))
        if not overlap:continue
        planes={h.name:refit.planes(h) for h in hulls}
        ev=armor.evaluated_get(deps);mesh=ev.to_mesh();mesh.calc_loop_triangles()
        mw=armor.matrix_world;tco=[tuple(mw@v.co) for v in mesh.vertices]
        mt=BVHTree.FromPolygons(tco,[tuple(t.vertices) for t in mesh.loop_triangles],all_triangles=True)
        tmat=[t.material_index for t in mesh.loop_triangles]
        a_pts=np.array([aco[atr[b]].mean(axis=0) for a,b in overlap])
        c_pts=np.array([cco[ctr[a]].mean(axis=0) for a,b in overlap])
        a_in=np.zeros(len(overlap),bool);c_in=np.zeros(len(overlap),bool);c_hull=['']*len(overlap)
        for name,pl in planes.items():
            a_in|=inside(pl,a_pts);ci=inside(pl,c_pts)
            for k in np.flatnonzero(ci):c_hull[k]=name
            c_in|=ci
        for k,(a,b) in enumerate(overlap):
            _,_,face,_=mt.find_nearest(tuple(a_pts[k]));m=names[tmat[face]] if face is not None else None
            kind=('armour inside hull' if a_in[k] else 'ARMOUR OUTSIDE EVERY HULL')+' / '+('cloth inside '+c_hull[k] if c_in[k] else 'cloth outside hulls')
            tally[kind]+=1;by_material[f'{m} | {kind}']+=1
            if not a_in[k] and len(gap_points)<600:gap_points.append(dict(frame=frame,material=m,armour=list(map(float,a_pts[k]))))
        ev.to_mesh_clear();frames.append(dict(frame=frame,pairs=len(overlap)))
    gap=np.array([p['armour'] for p in gap_points]) if gap_points else np.zeros((0,3))
    result=dict(round='R93 hull diagnosis',candidate_sha256=r['candidate_sha256'],frames=frames,
        tally=dict(tally.most_common()),by_material=dict(by_material.most_common()),
        gap_bounds=dict(min=gap.min(axis=0).tolist(),max=gap.max(axis=0).tolist()) if len(gap) else None,
        hulls=[h.name for h in hulls],gap_points=gap_points)
    (OUT/'hull_diagnosis.json').write_text(json.dumps(result,indent=2),encoding='utf-8')
    print('## R93 hull diagnosis',result['tally'],flush=True)

if __name__=='__main__':main()
