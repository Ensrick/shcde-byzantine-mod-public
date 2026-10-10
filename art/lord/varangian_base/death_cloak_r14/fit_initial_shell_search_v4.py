"""Bounded local3D rest search against the actual2mm garment shell.

No simulated/display trajectory edits. Preserve all120 anchors and lower cape.
Each accepted local patch move decreases total actual body/equipment contacts.
"""
import bpy,json,sys,numpy as np,itertools
from pathlib import Path
here=Path(__file__).parent;sys.path.insert(0,str(here.parents[2]/'tools'))
import gear_kit as gk
out=Path(sys.argv[-1]);assert not out.exists();out.mkdir(parents=True)
data=np.load(out.parent/'rest_fit_v3/rest_fit.npz');q=data['positions'];original=data['original'];pins=set(data['pins'].tolist());source=bpy.data.objects['Lord_R14_Unified_Native_Cloth']
for ob in bpy.context.scene.objects:
    for m in ob.modifiers:
        if m.type=='CLOTH':m.show_viewport=False
bpy.context.scene.frame_set(120);bpy.context.view_layer.update();bodies=[]
for ob in bpy.context.scene.objects:
    if ob.type!='MESH' or ob.hide_render or ob==source or 'Cloak' in ob.name or 'cloak' in ob.name or 'Cloth' in ob.name:continue
    _,tri=gk.world_mesh(ob)
    if len(tri):bodies.append((ob.name,gk.world_bvh(ob)))
mesh=source.data.copy();probe=bpy.data.objects.new('R14 private rest-shell fitting probe',mesh);bpy.context.scene.collection.objects.link(probe);probe.shape_key_clear();probe.hide_render=True
solid=probe.modifiers.new('Actual2mm garment shell','SOLIDIFY');solid.thickness=.002;solid.offset=0
def contacts(points):
    mesh.vertices.foreach_set('co',points.ravel());mesh.update();bpy.context.view_layer.update();v,t=gk.world_mesh(probe)
    assert len(v)==2*len(points)
    tree=gk.world_bvh(probe);bad={name:pairs for name,body in bodies if (pairs:=tree.overlap(body))}
    return bad,t
edges=[tuple(e.vertices) for e in source.data.edges];directions=[np.array(d,dtype=float)/np.linalg.norm(d) for d in itertools.product([-1,0,1],repeat=3) if any(d)]
history=[];bad,tri=contacts(q);score=sum(len(p) for p in bad.values())
for cycle in range(12):
    if score==0:break
    improved=False
    for name in list(bad):
        if name not in bad:continue
        seed={int(j)%len(q) for i,k in bad[name] for j in tri[i]}-pins
        seed={i for i in seed if i<1491};assert seed,('No permitted free rest points',name)
        weights=np.zeros(len(q));weights[list(seed)]=1;next_ring=set()
        for a,b in edges:
            if a in seed:next_ring.add(b)
            if b in seed:next_ring.add(a)
        for i in next_ring-seed:
            if i not in pins and i<1491:weights[i]=.2
        chosen=None;chosen_bad=None;chosen_tri=None;best_score=score
        for magnitude in [.0005,.001,.002,.003,.004,.006,.008]:
            for direction in directions:
                points=q+weights[:,None]*direction*magnitude
                if np.linalg.norm(points-original,axis=1).max()>.03:continue
                found,tt=contacts(points);count=sum(len(p) for p in found.values())
                if count<best_score:chosen=points;chosen_bad=found;chosen_tri=tt;best_score=count
                if count==0:break
            if best_score==0:break
        if chosen is not None:
            q=chosen;bad=chosen_bad;tri=chosen_tri;score=best_score;improved=True
            history.append(dict(cycle=cycle,patch=name,pairs=score,maximum_rest_displacement_m=float(np.linalg.norm(q-original,axis=1).max())))
            print('## Shell rest search',cycle,name,'pairs',score,flush=True)
        if score==0:break
    if not improved:break
bad,_=contacts(q);assert np.array_equal(q[list(pins)],original[list(pins)]) and np.array_equal(q[1491:],original[1491:])
np.savez_compressed(out/'rest_fit.npz',positions=q,original=original,triangles=data['triangles'],pins=np.array(sorted(pins)))
receipt=dict(pass_shell=not bad,contacts={n:len(p) for n,p in bad.items()},maximum_displacement_m=float(np.linalg.norm(q-original,axis=1).max()),
    anchors_and_lower_cape_exact=True,history=history,scope='Whole proposed3D rest including actual2mm Solidify versus all displayed body/gear; bounded local rest changes only. No simulated/display projection, source/body changes, full death/self-contact or author approval.')
(out/'rest_fit.json').write_text(json.dumps(receipt,indent=2));print('## Shell rest complete',not bad,receipt['contacts'],flush=True)
