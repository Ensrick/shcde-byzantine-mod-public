"""Fresh soft R58-style cape on R65 captured colliders; caches cannot cross actions."""
from pathlib import Path
H=Path(__file__).resolve().parent;R=H.parents[3]
source=R/'art/cataphract/review/soft_melee_cape_r58/solve.py'
code=source.read_text(encoding='utf-8')
old="OUT = Path('D:/CodexScratch/shcde-byzantine-mod/cataphract/soft_melee_cape_r58')"
assert code.count(old)==1
code=code.replace(old,"OUT = Path('D:/CodexScratch/shcde-byzantine-mod/cataphract/lance_thrust_r65')")
code=code.replace("INPUT = OUT.parent / 'mace_swing_r55'","INPUT = OUT")
# The standing cloak wraps the shoulder, not just the back of an axis-aligned
# torso. The old rear-height field sends all contacts along world +Y. Preserve
# its barding fields, but use the actual body's nearest 3D surface/normal.
insertion='''
old_body = """            bf = sample(at(tf, back), XS, ZS, x[:, 0], x[:, 2])
            hit = (x[:, 1] < bf + CONFIG['back_margin']) & (x[:, 1] > bf - .15) & (invm > 0)
            if hit.any():
                contacts['back'] += int(hit.sum()); vy = (x[hit, 1] - xp[hit, 1]); x[hit, 1] = bf[hit] + CONFIG['back_margin']
                xp[hit, 1] = x[hit, 1] - np.maximum(vy, 0)
"""
new_body = """            for vertex in FREE:
                point=Vector(x[vertex].tolist()); ca,na,da=body_nearest(tf,point)
                signed=(point-ca).dot(na)
                if da < .12 and signed < CONFIG['back_margin']:
                    contacts['back']+=1
                    offset=np.array(na)*(CONFIG['back_margin']-signed)
                    velocity=x[vertex]-xp[vertex]
                    x[vertex]+=offset
                    # Remove inward normal velocity; retain tangential motion.
                    inward=min(0,float(velocity@np.array(na)))
                    xp[vertex]=x[vertex]-(velocity-inward*np.array(na))
"""
source=replace_once(source,old_body,new_body)
tree_setup="""
# Exact captured meshes, no missing/empty collision selection.
body_trees=[]
for phase in range(P):
    a=cap['collider_Rider'][phase];b=cap['collider_Helmet'][phase]
    q=np.concatenate([a,b]);faces_body=meta['faces']['collider_Rider']+[[i+len(a) for i in face] for face in meta['faces']['collider_Helmet']]
    assert len(q)>1000 and len(faces_body)>1000
    body_trees.append(BVHTree.FromPolygons(q.tolist(),faces_body))
def body_nearest(time,point):
    low=int(math.floor(time))%P;high=(low+1)%P;u=time-math.floor(time)
    a=body_trees[low].find_nearest(point);b=body_trees[high].find_nearest(point)
    assert a[0] is not None and b[0] is not None
    location=a[0].lerp(b[0],u);normal=a[1].lerp(b[1],u)
    assert normal.length>1e-6
    normal.normalize();return location,normal,(point-location).length
"""
source=replace_once(source,"sub = CONFIG['substeps']; dt = 1 / 40 / sub; g = np.array([0, 0, -9.81])",tree_setup+"\\nsub = CONFIG['substeps']; dt = 1 / 40 / sub; g = np.array([0, 0, -9.81])")
'''
marker="exec(compile(source, str(SOURCE), 'exec'), {"
assert code.count(marker)==1
code=code.replace(marker,insertion+'\n'+marker)
exec(compile(code,str(source),'exec'),{'__file__':str(source),'__name__':'__main__'})
