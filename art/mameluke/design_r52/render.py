"""R52 tail-opening trim: derive its ribbon from the actual R7 boundary.

Preserve the R51j native cloth bake, rider/horse action and original trim source.
No simulation. Render-only candidate and complete stride contact review.
"""
from pathlib import Path
import sys,json,hashlib
import bpy,numpy as np
from mathutils import Matrix,Vector
from mathutils.bvhtree import BVHTree
H=Path(__file__).resolve().parent;OLD=H.parent/'design_r51'
OUT=Path('D:/CodexArt/shcde-mameluke-design/design_r52');OUT.mkdir(parents=True,exist_ok=True)
src=OLD/'render.py';code=src.read_text();prefix=code.split('# ---- R51h: identify and rig')[0]
marker="if 'outdir' in ARGS: OUT = W / ARGS['outdir']"
assert prefix.count(marker)==1
prefix=prefix.replace(marker,marker+f"\nOUT=Path({str(OUT)!r}); OUT.mkdir(parents=True,exist_ok=True); RECEIPT=Path({str(H/'render_setup_receipt.json')!r})")
sys.argv=['render.py','--','cache=r51j','skip_checks=1','modes=none']
g={'__file__':str(src),'__name__':'__main__'};exec(compile(prefix,str(src),'exec'),g)
import rigid_partition as rp
# Reproduce exactly the two existing R13 accessory treatments; R12 is separate.
g['TAIL_NAMES']=['Cataphract_R13_Upper_Tail_Lamellar_Closure','Cataphract_R13_Arched_Tail_Opening_Leather']
g['RPH']=25;g['MODES']=['tailrig'];g['ARGS']['tail_exclude']='lower'
block=code.split("if 'tailrig' in MODES:",1)[1].split("    for v, d in (('rump'",1)[0]
tailcache=OUT/'unchanged_r13_positions.npz'
if not tailcache.exists():
    exec(compile("if 'tailrig' in MODES:"+block,str(src),'exec'),g)
    np.savez_compressed(tailcache,**{nm:positions for nm,(_,positions) in g['TAIL'].items()})
else:
    g['m']['pose'](0.,'riding',upper_t=g['UPPER_T'])
    cached=np.load(tailcache)
    for name in g['TAIL_NAMES']:
        ob=g['by'][name];sol=[(x,x.show_viewport) for x in ob.modifiers if x.type=='SOLIDIFY']
        for x,_ in sol:x.show_viewport=False
        bpy.context.view_layer.update();dg=bpy.context.evaluated_depsgraph_get();e=ob.evaluated_get(dg)
        me=bpy.data.meshes.new_from_object(e,preserve_all_data_layers=True,depsgraph=dg);me.transform(e.matrix_world)
        for x,v in sol:x.show_viewport=v
        cp=bpy.data.objects.new(name+'_R52_Unchanged_R51j',me);g['scene'].collection.objects.link(cp)
        for i,s in enumerate(ob.material_slots):cp.material_slots[i].link='DATA';cp.material_slots[i].material=s.material
        for x,_ in sol:
            so=cp.modifiers.new(x.name,'SOLIDIFY');so.thickness=x.thickness;so.offset=x.offset;so.use_rim=x.use_rim;so.use_even_offset=x.use_even_offset
        g['TAIL'][name]=(cp,cached[name]);g['m']['extra_hidden'].add(ob)
    oldstate=g['state']
    def restored_state(after):
        oldstate(after)
        for name,(cp,_) in g['TAIL'].items():cp.hide_render=not after
        if after:g['m']['enforce']()
    g['state']=restored_state
nm='Cataphract_R12_Leather_Tail_Parting_Edges';native=g['by'][nm]
z=np.load(OUT/'attachment_inputs.npz');ref=z['trim_ref'];r7p=z['loop_R7'];r7t=z['r7_tris']
assert np.array_equal(r7p,g['loop'][g['ARMOR'][1]])
# Retain exact R51j bad attachment as the before comparison, not as a new source.
tt,bw,pp,dd=rp.closest_on_triangles(ref,r7p[0],r7t)
N0=rp.vertex_normals(r7p[0],r7t);n0=(bw[:,:,None]*N0[r7t[tt]]).sum(1);n0/=np.linalg.norm(n0,axis=1,keepdims=True)
offs=((ref-pp)*n0).sum(1);before=[]
for k in range(32):
    Nk=rp.vertex_normals(r7p[k],r7t);nk=(bw[:,:,None]*Nk[r7t[tt]]).sum(1);nk/=np.linalg.norm(nk,axis=1,keepdims=True)
    before.append((bw[:,:,None]*r7p[k][r7t[tt]]).sum(1)+offs[:,None]*nk)
mods=[(x,x.show_viewport) for x in native.modifiers if x.type=='SOLIDIFY']
for x,_ in mods:x.show_viewport=False
g['m']['pose'](0.,'riding',upper_t=g['UPPER_T']);bpy.context.view_layer.update()
dg=bpy.context.evaluated_depsgraph_get();e=native.evaluated_get(dg)
me=bpy.data.meshes.new_from_object(e,preserve_all_data_layers=True,depsgraph=dg);me.transform(e.matrix_world)
for x,v in mods:x.show_viewport=v
old=bpy.data.objects.new('R52_Before_R51j_Tail_Trim',me);g['scene'].collection.objects.link(old)
for i,s in enumerate(native.material_slots):old.material_slots[i].link='DATA';old.material_slots[i].material=s.material
for x,_ in mods:
    so=old.modifiers.new(x.name,'SOLIDIFY');so.thickness=x.thickness;so.offset=x.offset;so.use_rim=x.use_rim;so.use_even_offset=x.use_even_offset
# Select native tail slit by geometry in the unchanged original reference:
# posterior, near centre, vertical edge. Use topology identities in all phases.
r7=g['garments'][g['ARMOR'][1]];counts={};owners={}
for pl in r7.data.polygons:
    for a,b in pl.edge_keys:
        key=tuple(sorted((a,b)));counts[key]=counts.get(key,0)+1;owners[key]=tuple(pl.vertices)
source=z['r7_original'][0]
selected=[(k,owners[k]) for k,n in counts.items() if n==1 and source[list(k),1].mean()>.45 and abs(source[list(k),0].mean())<.12 and abs(source[k[0],2]-source[k[1],2])>.015]
assert len(selected)==44,len(selected)
# Preserve all non-tail hem edges; remove overlapping duplicate tail ribbons.
hem,old_boundary=g['edges'][g['ARMOR'][1]];keys={k for k,_ in selected}
remain=[(k,f) for k,f in old_boundary if k not in keys]
assert len(remain)>0
def make_mesh(name,boundary,material):
    mesh=bpy.data.meshes.new(name);mesh.from_pydata([(0,0,0)]*(4*len(boundary)),[],[tuple(range(i*4,i*4+4)) for i in range(len(boundary))]);mesh.materials.append(material)
    uv=mesh.uv_layers.new(name='UVMap')
    for pl in mesh.polygons:
        for j,li in enumerate(pl.loop_indices):uv.data[li].uv=((0,0),(0,1),(1,1),(1,0))[j]
    return mesh
hem.data=make_mesh('R52_NonTail_Hem',remain,hem.material_slots[0].material)
g['edges'][g['ARMOR'][1]]=(hem,remain)
# Frame normals use the native polygon winding, oriented away from horse at
# phase zero. Ribbon lies on the actual surface, 9 mm above its inner layer
# (barding shell is 4 mm outward). No offset extrapolation from an old pose.
q0=r7p[0];body0=z['body'][0];bfaces=json.loads((g['W']/'capture_topology.json').read_text())['collider_faces']['Horse'];bt=BVHTree.FromPolygons([Vector(x) for x in body0],bfaces)
sign=[]
for (a,b),f in selected:
    p=q0[list(f)];normal=np.cross(p[1]-p[0],p[2]-p[0]);normal/=np.linalg.norm(normal)
    mid=(q0[a]+q0[b])*.5;hit=bt.find_nearest(Vector(mid));sign.append(1 if np.dot(normal,mid-np.array(hit[0]))>0 else -1)
adj={};face_by_edge=dict(selected)
for (a,b),_ in selected:adj.setdefault(a,[]).append(b);adj.setdefault(b,[]).append(a)
assert all(len(v) in (1,2) for v in adj.values())
unseen=set(adj);chains=[]
while unseen:
    ends=[i for i in unseen if len(adj[i])==1];assert ends
    node=max(ends,key=lambda i:q0[i,2]);chain=[];prev=None
    while node is not None:
        chain.append(node);unseen.remove(node);nxt=[i for i in adj[node] if i!=prev and i in unseen]
        prev,node=node,nxt[0] if nxt else None
    chains.append(chain)
assert len(chains)==2 and sum(len(c)-1 for c in chains)==44
nodes=[i for c in chains for i in c];index={i:j for j,i in enumerate(nodes)}
faces=[(2*index[a],2*index[b],2*index[b]+1,2*index[a]+1) for c in chains for a,b in zip(c,c[1:])]
candidate=[]
for q in r7p:
    # Average only the adjoining tail-edge face frames. Whole-surface normals
    # mix in folds on the other side of the curtain and can point inward.
    edge_normals={}
    for j,(edge,f) in enumerate(selected):
        p=q[list(f)];n=np.cross(p[1]-p[0],p[2]-p[0]);edge_normals[edge]=n/max(np.linalg.norm(n),1e-12)*sign[j]
    verts=[]
    for node in nodes:
        n=np.sum([edge_normals[tuple(sorted((node,other)))] for other in adj[node]],axis=0);n/=max(np.linalg.norm(n),1e-12);insets=[]
        for other in adj[node]:
            f=face_by_edge[tuple(sorted((node,other)))];v=q[list(f)].mean(0)-(q[node]+q[other])*.5
            v-=n*np.dot(v,n);insets.append(v)
        inward=np.mean(insets,axis=0);width=min(.018,min(np.linalg.norm(v) for v in insets)*1.25)
        inward/=max(np.linalg.norm(inward),1e-12)
        p=q[node]+n*.009;verts.extend([p,p+inward*width])
    candidate.append(verts)
candidate=np.array(candidate);before=np.array(before)
normal0=rp.vertex_normals(q0,r7t)
for j,f in enumerate(faces):
    p=candidate[0,list(f)];n=np.cross(p[1]-p[0],p[2]-p[0])
    if np.dot(n,normal0[nodes[f[0]//2]])<0:faces[j]=tuple(reversed(f))
mesh=bpy.data.meshes.new('R52_Continuous_Tail_Ribbon');mesh.from_pydata(candidate[0].tolist(),[],faces);mesh.materials.append(native.material_slots[0].material)
uv=mesh.uv_layers.new(name='UVMap')
for pl in mesh.polygons:
    for vi,li in zip(pl.vertices,pl.loop_indices):uv.data[li].uv=(vi%2,(vi//2)/len(nodes))
trim=bpy.data.objects.new('Mameluke_R52_Surface_Anchored_Tail_Trim',mesh);g['scene'].collection.objects.link(trim)
so=trim.modifiers.new('Native trim thickness','SOLIDIFY');so.thickness=.003;so.offset=1.;so.use_even_offset=False
g['m']['extra_hidden'].add(native)
def pose(ph,after):
    g['TAIL'][nm]=(trim,candidate) if after else (old,before)
    old.hide_render=after;trim.hide_render=not after
    g['state'](True);g['m']['pose'](ph*.8/32,'riding',upper_t=g['UPPER_T']);g['set_barding'](ph)
    if after:
        # R51j's hanging hind is intentionally unclosed. Follow its actual
        # sample 32 on the last half-frame, not sample 0 from a closed loop.
        i=int(np.floor(ph))%32;u=ph-np.floor(ph)
        tq=(1-u)*candidate[i]+u*candidate[i+1]
        trim.data.vertices.foreach_set('co',tq.ravel());trim.data.update();bpy.context.view_layer.update()
    old.hide_render=after;trim.hide_render=not after
g['VIEWS']['rump']=(Vector((0.,.55,1.15)),(-.55,-.7,-.45),1.3)
g['VIEWS']['rear']=(Vector((0.,.55,1.12)),(0,-1,-.18),1.55)
checks=[]
for ph in np.arange(0,32,.5):
    pose(float(ph),True);tree,legflag=g['body_tree']();q,faces=g['surface'](trim)
    hit,_=g['body_hits'](tree,legflag,q);pairs=tree.overlap(BVHTree.FromPolygons([Vector(x) for x in q],faces,all_triangles=True))
    checks.append({'phase':float(ph),'inside':hit,'surface_crossing_pairs':len(pairs)})
audit={'source_loop_sha256':g['sha'](g['W']/'native_physics_loop_r51j.npz'),'selected_native_tail_edges':[list(k) for k,_ in selected],'continuous_chains':chains,'non_tail_hem_edges_kept':len(remain),'tail_duplicate_hem_edges_removed':len(old_boundary)-len(remain),'offset_m':.009,'width_max_m':.018,'solidify_even_offset':False,'shell_thickness_m':.003,'checks':checks,'source_model_sha256':g['sha'](g['ms'].MAM),'scope':'R12 tail trim only; R7/R6 cached positions untouched, R13 treatment reproduced unchanged, no rider or horse pose edits'}
(H/'contact_audit.json').write_text(json.dumps(audit,indent=2)+'\n')
np.savez_compressed(OUT/'tail_trim_candidate.npz',positions=candidate,before_positions=before)
print('## R52 audit inside',max(sum(h['vertices'] for h in x['inside'].values()) for x in checks),'crossing pairs',max(x['surface_crossing_pairs'] for x in checks),flush=True)
assert all(x['surface_crossing_pairs']==0 and sum(h['vertices'] for h in x['inside'].values())==0 for x in checks), 'Trim clearance failed; do not publish preview'
for ph in (0,8,16,25):
    for after in (False,True):
        pose(ph,after)
        for view in ('rump','rear'):
            g['shoot'](OUT/'stills'/f'{"after" if after else "before"}_{view}_p{ph:02d}.png',view,640)
for ph in range(0,32,2):
    pose(ph,True)
    for view in ('rump','side'):
        g['shoot'](OUT/'frames'/view/f'{ph:02d}.png',view,512)
    print('## R52 stride frame',ph,flush=True)
assert g['sha'](g['ms'].MAM)==g['ms'].MAM_SHA
(H/'media_receipt.json').write_text(json.dumps({'frames':g['report']['frames'],'author_review':'pending','source_preserved':True},indent=2)+'\n')
print('## R52 native trim preview complete',flush=True)
