"""Fresh soft R58-style cape on R67 captured colliders; caches cannot cross actions."""
from pathlib import Path
H=Path(__file__).resolve().parent;R=H.parents[3]
source=R/'art/cataphract/review/soft_melee_cape_r58/solve.py'
code=source.read_text(encoding='utf-8')
old="OUT = Path('D:/CodexScratch/shcde-byzantine-mod/cataphract/soft_melee_cape_r58')"
assert code.count(old)==1
code=code.replace(old,"OUT = Path('D:/CodexScratch/shcde-byzantine-mod/cataphract/downward_lance_r67')")
code=code.replace("INPUT = OUT.parent / 'mace_swing_r55'","INPUT = OUT")
insertion=r'''

old_body="""            bf = sample(at(tf, back), XS, ZS, x[:, 0], x[:, 2])
            hit = (x[:, 1] < bf + CONFIG['back_margin']) & (x[:, 1] > bf - .15) & (invm > 0)
            if hit.any():
                contacts['back'] += int(hit.sum()); vy = (x[hit, 1] - xp[hit, 1]); x[hit, 1] = bf[hit] + CONFIG['back_margin']
                xp[hit, 1] = x[hit, 1] - np.maximum(vy, 0)
"""
new_body="""            phase=int(math.floor(tf))%P
            normals_body,offsets_body=body_planes[phase]
            signed=x[FREE]@normals_body.T-offsets_body[None,:]
            closest=np.argmax(signed,axis=1);distance=signed[np.arange(len(FREE)),closest]
            hit=distance<CONFIG['back_margin']
            if hit.any():
                ids=FREE[hit];normal=normals_body[closest[hit]];amount=CONFIG['back_margin']-distance[hit]
                velocity=x[ids]-xp[ids];x[ids]+=normal*amount[:,None]
                inward=np.minimum(0,np.sum(velocity*normal,axis=1));xp[ids]=x[ids]-(velocity-inward[:,None]*normal)
                contacts['back']+=int(hit.sum())
            arms=at(tf,proxy['arms'])
            for arm in arms:
                for segment,radius in [(0,.07),(1,.055)]:
                    a,b=arm[segment],arm[segment+1];axis=b-a
                    u=np.clip((x[FREE]-a)@axis/(axis@axis),0,1);nearest=a+u[:,None]*axis
                    delta=x[FREE]-nearest;distance=np.linalg.norm(delta,axis=1);hit=distance<radius+CONFIG['back_margin']
                    if hit.any():
                        assert np.all(distance[hit]>1e-6)
                        ids=FREE[hit];normal=delta[hit]/distance[hit,None];amount=radius+CONFIG['back_margin']-distance[hit]
                        velocity=x[ids]-xp[ids];x[ids]+=normal*amount[:,None]
                        inward=np.minimum(0,np.sum(velocity*normal,axis=1));xp[ids]=x[ids]-(velocity-inward[:,None]*normal)
                        contacts['back']+=int(hit.sum())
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
    body_trees.append(BVHTree.FromBMesh(bm));body_planes.append((np.array([list(n) for n,d in planes]),np.array([d for n,d in planes])));bm.free()
"""
source=replace_once(source,"sub = CONFIG['substeps']; dt = 1 / 40 / sub; g = np.array([0, 0, -9.81])",setup+"\nsub = CONFIG['substeps']; dt = 1 / 40 / sub; g = np.array([0, 0, -9.81])")

source=replace_once(source,"for arg in sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []:","CONFIG['warm_file']=''\nfor arg in sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []:")
source=replace_once(source,'x = T[0].copy(); xp = x.copy(); frames_total',"x = T[0].copy(); xp = x.copy()\nif CONFIG['warm_file']:\n    warm=np.load(CONFIG['warm_file'])[CAPE];assert warm.shape==(P+1,285,3)\n    x=warm[-1].copy();xp=x-(warm[-1]-warm[-2])/sub\nframes_total")

source=replace_once(source,"CONFIG['warm_file']=''", "CONFIG['warm_file']='';CONFIG['velocity_drag']=12.0")
source=replace_once(source,'            v = (x - xp) / dt','            v = (x - xp) / dt\n            v *= math.exp(-CONFIG[\'velocity_drag\']*dt)')

source=replace_once(source,"for frame in range(frames_total + 1):", "cycle_start=x.copy();cycle_start_xp=xp.copy();shooting=[];cycle_rows=[];cycle_sets=[]\nfor frame in range(frames_total + 1):")
source=replace_once(source,"    if frame % LOOP == 0: print('## settling cycle', frame // LOOP, flush=True)","    cycle_rows.append(x.copy())\n    if frame>0 and frame%LOOP==0:\n        cycle_sets.append(np.array(cycle_rows));cycle_rows=[]\n        error=float(np.linalg.norm(x-cycle_start,axis=1).max());shooting.append(error)\n        print('## periodic shooting',frame//LOOP,error*1000,flush=True)\n        if frame<frames_total:\n            x=.65*cycle_start+.35*x;xp=.65*cycle_start_xp+.35*xp\n            cycle_start=x.copy();cycle_start_xp=xp.copy();cycle_rows=[x.copy()]\n    if frame % LOOP == 0: print('## settling cycle', frame // LOOP, flush=True)")
source+="\nnp.savez_compressed(od/'cycles.npz',cape=np.array(cycle_sets))\n(od/'shooting.json').write_text(json.dumps({'method':'under-relaxed shooting for periodic position and Verlet previous-position states; final full physical cycle unblended','mix':.35,'raw_endpoint_max_m':shooting},indent=2),encoding='utf-8')\n"


# Solve distance and collision constraints together. The old ordering completed
# all distance iterations before a final surface projection, stretching the
# collar immediately after its lengths had been solved.
start=source.index('            # collisions: stay above')
end=source.index("        assert np.isfinite(x).all()",start)
collision=source[start:end]
source=source[:start]+source[end:]
needle='            # collisions: stay above'
insert_at=source.index("        assert np.isfinite(x).all()")
# Move the collision block one indentation level into the iteration loop.
source=source[:insert_at]+''.join('    '+line if line.strip() else line for line in collision.splitlines(True))+source[insert_at:]
'''
marker="exec(compile(source, str(SOURCE), 'exec'), {"
assert code.count(marker)==1
code=code.replace(marker,insertion+'\n'+marker)
exec(compile(code,str(source),'exec'),{'__file__':str(source),'__name__':'__main__'})
