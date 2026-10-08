"""Fresh soft R58-style cape on R65 captured colliders; caches cannot cross actions."""
from pathlib import Path
H=Path(__file__).resolve().parent;R=H.parents[3]
source=R/'art/cataphract/review/soft_melee_cape_r58/solve.py'
code=source.read_text(encoding='utf-8')
old="OUT = Path('D:/CodexScratch/shcde-byzantine-mod/cataphract/soft_melee_cape_r58')"
assert code.count(old)==1
code=code.replace(old,"OUT = Path('D:/CodexScratch/shcde-byzantine-mod/cataphract/lance_thrust_r65')")
code=code.replace("INPUT = OUT.parent / 'mace_swing_r55'","INPUT = OUT")
insertion='''
old_body="""            bf = sample(at(tf, back), XS, ZS, x[:, 0], x[:, 2])
            hit = (x[:, 1] < bf + CONFIG['back_margin']) & (x[:, 1] > bf - .15) & (invm > 0)
            if hit.any():
                contacts['back'] += int(hit.sum()); vy = (x[hit, 1] - xp[hit, 1]); x[hit, 1] = bf[hit] + CONFIG['back_margin']
                xp[hit, 1] = x[hit, 1] - np.maximum(vy, 0)
"""
new_body="""            low=int(math.floor(tf))%P;high=(low+1)%P;fraction=tf-math.floor(tf)
            arms=proxy['arms'][low]*(1-fraction)+proxy['arms'][high]*fraction
            for vertex in FREE:
                point=Vector(x[vertex].tolist());result=body_trees[low].find_nearest(point)
                assert result[0] is not None
                inside=all(n.dot(point)<=offset+1e-7 for n,offset in body_planes[low])
                distance=(point-result[0]).length
                if inside or distance<CONFIG['back_margin']:
                    direction=(result[0]-point) if inside else (point-result[0])
                    if direction.length<1e-8:direction=result[1].copy()
                    direction.normalize();amount=distance+CONFIG['back_margin'] if inside else CONFIG['back_margin']-distance
                    x[vertex]+=np.array(direction)*amount
                    xp[vertex]+=np.array(direction)*amount
                    contacts['back']+=1
                for arm in arms:
                    for segment,radius in [(0,.07),(1,.055)]:
                        a,b=arm[segment],arm[segment+1];axis=b-a
                        u=np.clip((x[vertex]-a)@axis/(axis@axis),0,1);nearest=a+u*axis
                        delta=x[vertex]-nearest;distance=np.linalg.norm(delta)
                        if distance<radius+CONFIG['back_margin']:
                            assert distance>1e-6
                            offset=delta*((radius+CONFIG['back_margin']-distance)/distance)
                            x[vertex]+=offset;xp[vertex]+=offset;contacts['back']+=1
"""
source=replace_once(source,old_body,new_body)
setup="""
import bmesh
proxy=np.load(IN/'body_proxy.npz');body_trees=[];body_planes=[]
for phase in range(P):
    points=cap['collider_Rider'][phase,proxy['core_indices']]
    assert len(points)>100
    bm=bmesh.new()
    for point in points:bm.verts.new(point.tolist())
    bmesh.ops.convex_hull(bm,input=list(bm.verts),use_existing_faces=False)
    bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
    center=Vector(points.mean(0).tolist());planes=[]
    for face in bm.faces:
        normal=face.normal.copy();position=face.calc_center_median()
        if normal.dot(position-center)<0:normal=-normal
        planes.append((normal,normal.dot(position)))
    assert len(planes)>10
    body_trees.append(BVHTree.FromBMesh(bm));body_planes.append(planes);bm.free()
"""
source=replace_once(source,"sub = CONFIG['substeps']; dt = 1 / 40 / sub; g = np.array([0, 0, -9.81])",setup+"\\nsub = CONFIG['substeps']; dt = 1 / 40 / sub; g = np.array([0, 0, -9.81])")
'''
marker="exec(compile(source, str(SOURCE), 'exec'), {"
assert code.count(marker)==1
code=code.replace(marker,insertion+'\n'+marker)
exec(compile(code,str(source),'exec'),{'__file__':str(source),'__name__':'__main__'})
