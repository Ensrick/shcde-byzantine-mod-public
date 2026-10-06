"""R93 diagnosis only: where the approved R92 loop cape crosses the armour.

Open review/mantle_round_r92/_work/segmented/riding_loop_fit.blend. For each of
the 121 loop frames, every crossing triangle pair between the loop cloth display
(subdivided + solidified, as rendered) and the armour display is mapped to the
cloth grid (15 rows x 49 columns; row 0 is the pinned neckline) through the
nearest native loop vertex, and to the armour material through the nearest
armour triangle. Writes review/collar_clearance_r93/diagnosis.json. No edits.
"""
import sys,json
from collections import Counter
from pathlib import Path
import bpy,numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from mathutils.kdtree import KDTree
HERE=Path(__file__).resolve().parent;sys.path.insert(0,str(HERE))
import mantle_motion_r89 as recipe
base=recipe.base
SRC=HERE.parents[1]/'review/mantle_round_r92'
OUT=HERE.parents[1]/'review/collar_clearance_r93'

def main():
    OUT.mkdir(exist_ok=True)
    r=json.loads((SRC/'riding_loop_receipt.json').read_text())
    assert recipe.sha(bpy.data.filepath)==r['candidate_sha256']
    loop=np.load(r['native_samples'])['world'];assert loop.shape==(121,735,3)
    cloth=bpy.data.objects[r['loop_native_mesh']]
    armor=bpy.data.objects['BR_R89_Display_Warrior_Part_Upper']
    scene=bpy.context.scene;start=r['start']
    frames=[];rows=Counter();cols=Counter();mats=Counter();pairs_by_row_mat=Counter();points=[]
    for i in range(121):
        scene.frame_set(start+i);deps=bpy.context.evaluated_depsgraph_get()
        cco,ctr=base.hc.ac.world_mesh(cloth);aco,atr=base.hc.ac.world_mesh(armor)
        ct=BVHTree.FromPolygons(cco.tolist(),ctr.tolist(),all_triangles=True)
        at=BVHTree.FromPolygons(aco.tolist(),atr.tolist(),all_triangles=True)
        overlap=ct.overlap(at)
        ev=armor.evaluated_get(deps);mesh=ev.to_mesh();mesh.calc_loop_triangles()
        mw=armor.matrix_world
        tco=[mw@v.co for v in mesh.vertices]
        mt=BVHTree.FromPolygons([tuple(v) for v in tco],[tuple(t.vertices) for t in mesh.loop_triangles],all_triangles=True)
        tmat=[t.material_index for t in mesh.loop_triangles]
        names=[s.material.name if s.material else None for s in armor.material_slots]
        kd=KDTree(735)
        for k,co in enumerate(loop[i]):kd.insert(Vector(co),k)
        kd.balance()
        frame_rows=Counter()
        for a,b in overlap:
            cc=Vector(cco[ctr[a]].mean(axis=0));ac=Vector(aco[atr[b]].mean(axis=0))
            _,k,_=kd.find(cc);row,col=divmod(k,49)
            _,_,face,_=mt.find_nearest(ac);m=names[tmat[face]] if face is not None else None
            rows[row]+=1;cols[col]+=1;mats[m]+=1;pairs_by_row_mat[f'{row}|{m}']+=1;frame_rows[row]+=1
            if len(points)<4000:points.append(dict(i=i,row=row,col=col,material=m,cloth=list(map(float,cc))))
        ev.to_mesh_clear()
        frames.append(dict(index=i,frame=start+i,pairs=len(overlap),rows=dict(sorted(frame_rows.items()))))
        if i%30==0:print('## R93 diagnosed',i,len(overlap),flush=True)
    worst=max(frames,key=lambda f:f['pairs'])
    result=dict(round='R93 diagnosis',source=str(SRC),candidate_sha256=r['candidate_sha256'],
        total_pairs=sum(f['pairs'] for f in frames),frames_with_crossings=sum(1 for f in frames if f['pairs']),
        peak=worst,by_row=dict(sorted(rows.items())),by_column=dict(sorted(cols.items())),
        by_armor_material=dict(mats.most_common()),by_row_and_material=dict(pairs_by_row_mat.most_common(40)),
        frames=frames,sample_points=points)
    (OUT/'diagnosis.json').write_text(json.dumps(result,indent=2),encoding='utf-8')
    print('## R93 crossings by row',result['by_row'],'by material',result['by_armor_material'],flush=True)

if __name__=='__main__':main()
