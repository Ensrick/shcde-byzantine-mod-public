import sys,json,math,collections
from pathlib import Path
import bpy,numpy as np
from mathutils import Vector
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'team_shield_r9'))
import paint_common as r9
h=r9.h
CANDIDATE=HERE/'Sentinel_No_Boss_R10.blend'
BOSS=r9.r8.PREFIX+'VikingShieldMiddle_Circle.008'
def inner_loop(mesh):
    counts=collections.Counter()
    front=[p for p in mesh.polygons if p.normal.z>.1]
    for p in front:
        for a,b in zip(p.vertices,list(p.vertices[1:])+[p.vertices[0]]):counts[tuple(sorted((a,b)))]+=1
    # The inner ring is distinct from the outer rim and keeps all existing verts.
    edges=[(a,b) for (a,b),n in counts.items() if n==1 and max(math.hypot(mesh.vertices[i].co.x,mesh.vertices[i].co.y+.00808) for i in [a,b])<.2]
    adj=collections.defaultdict(list)
    for a,b in edges:adj[a].append(b);adj[b].append(a)
    assert len(adj)==32 and all(len(v)==2 for v in adj.values())
    loop=sorted(adj,key=lambda i:math.atan2(mesh.vertices[i].co.y+.00808,mesh.vertices[i].co.x))
    assert all(tuple(sorted((a,b))) in counts for a,b in zip(loop,loop[1:]+loop[:1]))
    return loop
def remove_boss_and_fill():
    o=bpy.data.objects[r9.WOOD];old=o.data;loop=inner_loop(old)
    ring=[old.vertices[i].co.copy() for i in loop]
    center=sum(ring,Vector())/len(ring)
    front_ids={i for p in old.polygons if p.normal.z>.1 for i in p.vertices}
    pts=np.array([list(old.vertices[i].co) for i in sorted(front_ids)])
    x=pts[:,0]-center.x;y=pts[:,1]-center.y
    design=np.column_stack([np.ones(len(pts)),x,y,x*x+y*y])
    fit=np.linalg.lstsq(design,pts[:,2],rcond=None)[0];center.z=float(fit[0])
    coords=[v.co.copy() for v in old.vertices];first=len(coords)
    for v in ring:
        # Half-radius ring interpolates the shallow parabolic source profile;
        # existing boundary coordinates stay exactly fixed.
        q=center+(v-center)*.5;q.z=center.z+.25*(v.z-center.z);coords.append(q)
    center_id=len(coords);coords.append(center)
    faces=[tuple(p.vertices) for p in old.polygons];original_count=len(faces)
    for j,a in enumerate(loop):
        k=(j+1)%len(loop);b=loop[k]
        faces.append((a,b,first+k,first+j))
        faces.append((first+j,first+k,center_id))
    new=bpy.data.meshes.new('Sentinel_Shield_Board_Closed_Front_R10');new.from_pydata(coords,[],faces);new.update()
    for m in old.materials:new.materials.append(m)
    paint_index=old.materials.find(r9.PAINT)
    for i,p in enumerate(new.polygons):
        if i<original_count:p.material_index=old.polygons[i].material_index;p.use_smooth=old.polygons[i].use_smooth
        else:p.material_index=paint_index;p.use_smooth=True
    for old_uv in old.uv_layers:
        uv=new.uv_layers.new(name=old_uv.name)
        for i,d in enumerate(old_uv.data):uv.data[i].uv=d.uv
        for p in new.polygons[original_count:]:
            for li,vi in zip(p.loop_indices,p.vertices):
                v=new.vertices[vi].co;uv.data[li].uv=((v.x-center.x)/.82+.5,(v.y-center.y)/.82+.5)
    # Preserve all old face team flags and extend the actual painted region.
    attr=new.attributes.new('sprite_team','FLOAT','FACE')
    for i,v in enumerate(attr.data):v.value=old.attributes['sprite_team'].data[i].value if i<original_count else 1
    o.data=new
    bpy.data.objects.remove(bpy.data.objects[BOSS],do_unlink=True)
    config={'regions':[{'object':r9.WOOD,'material':r9.PAINT,'expected_faces':114+len(faces)-original_count}]}
    (HERE/'team_region.json').write_text(json.dumps(config,indent=2))
    report={'removed_object':BOSS,'removed_vertices':219,'removed_faces':386,'original_board_vertices':len(old.vertices),'original_board_faces':original_count,'inner_boundary_vertices':loop,'added_vertices':len(coords)-len(old.vertices),'added_faces':len(faces)-original_count,'center_source':list(center),'inner_ring_radius_m':sum(math.hypot(v.x-center.x,v.y-center.y) for v in ring)/len(ring),'source_profile_fit':fit.tolist(),'fit_rms_m':float(np.sqrt(np.mean((design@fit-pts[:,2])**2))),'scope':'Connected cap of outward center opening; original rear opening/grip left intact, original outer boundaries under rim unchanged.'}
    return report
def setup_after():
    # Dress via R6 and list only live objects: R8 objects.json still names the boss.
    baseline=r9.r8.r6.CANDIDATE
    try:
        r9.r8.r6.CANDIDATE=CANDIDATE;rig,cam=r9.r8.r6.setup_after()
    finally:r9.r8.r6.CANDIDATE=baseline
    for n in json.loads((r9.r8.HERE/'objects.json').read_text()):
        if n in bpy.data.objects:bpy.data.objects[n].hide_render=False
    bpy.data.objects['Sentinel_Shield_Back'].hide_render=True
    h.render.HERE=HERE;return rig,cam
