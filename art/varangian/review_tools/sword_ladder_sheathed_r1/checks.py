"""All native frames: actual sheathed gear versus clothed body, arms, ladder, floor."""
import bpy,sys,math,json
from pathlib import Path
from mathutils import Vector
from mathutils.bvhtree import BVHTree
sys.path.insert(0,str(Path(__file__).absolute().parent))
from common import *
r=json.loads((OUT/'manifest.json').read_text());assert sha(OUT/r['candidate'])==r['candidate_sha256']
# Underlying source feet are intentionally completely masked under the visible boots.
# Verify the source emptiness and exact bind/Mask configuration before excluding them.
def foot_signature(o):
    return dict(vertices=[list(v.co) for v in o.data.vertices],polygons=[list(p.vertices) for p in o.data.polygons],weights=[[(g.group,g.weight) for g in v.groups] for v in o.data.vertices],groups=[(g.name,g.index) for g in o.vertex_groups],masks=[dict(vertex_group=m.vertex_group,invert=m.invert_vertex_group,viewport=m.show_viewport,render=m.show_render) for m in o.modifiers if m.type=='MASK'])
bpy.ops.wm.open_mainfile(filepath=r['source'],load_ui=False)
bpy.context.scene.frame_set(0);bpy.context.view_layer.update()
original_feet=bpy.data.objects['Male_Peasant_Feet'];foot_bind=foot_signature(original_feet)
e=original_feet.evaluated_get(bpy.context.evaluated_depsgraph_get());m=e.to_mesh()
assert not m.vertices and not m.polygons,'Source feet unexpectedly nonempty';e.to_mesh_clear()
bpy.ops.wm.open_mainfile(filepath=str(OUT/r['candidate']),load_ui=False)
assert foot_signature(bpy.data.objects['Male_Peasant_Feet'])==foot_bind,'Masked feet bind/config changed'
sc=bpy.context.scene;rig=bpy.data.objects['Shared_Humanoid_CC0_Rig']
names=['Varangian_Core_sword_shield_Weapon','Varangian climbing sword leather scabbard','Varangian climbing scabbard belt suspension']
props=[bpy.data.objects[n] for n in names]
body=[o for o in sc.objects if o.type=='MESH' and not o.hide_render and o not in props and (o.name.startswith(('Varangian_Armour','Varangian_Helmet','Sword Ladder Overnight R1 cloak | ')) or 'boot' in o.name.lower() or o.name in ('CC0_Head_Only','Male_Peasant_Arms','Overnight ladder preview only','Varangian_Core_sword_shield_Shield'))]
assert len(body)>10 and len(rig.data.bones)==65
def surface(o):
    e=o.evaluated_get(bpy.context.evaluated_depsgraph_get());m=e.to_mesh();m.calc_loop_triangles()
    v=[e.matrix_world@p.co for p in m.vertices];t=[tuple(x.vertices) for x in m.loop_triangles];e.to_mesh_clear()
    assert v and t and all(math.isfinite(x) for p in v for x in p),o.name
    return v,t,[[min(p[i] for p in v) for i in range(3)],[max(p[i] for p in v) for i in range(3)]]
issues=[];minimum={n:100 for n in names};hand_distance={'hand_l':[],'hand_r':[]}
for f in range(145):
    sc.frame_set(f);bpy.context.view_layer.update();surfaces={o.name:surface(o) for o in body}
    for o in props:
        v,t,bb=surface(o);minimum[o.name]=min(minimum[o.name],bb[0][2]);a=None
        if bb[0][2]<0:issues.append(dict(frame=f,prop=o.name,type='floor',z=bb[0][2]))
        for n,(bv,bt,other) in surfaces.items():
            if any(bb[1][i]<other[0][i] or other[1][i]<bb[0][i] for i in range(3)):continue
            if a is None:a=BVHTree.FromPolygons(v,t,all_triangles=True)
            hits=a.overlap(BVHTree.FromPolygons(bv,bt,all_triangles=True))
            if hits:issues.append(dict(frame=f,prop=o.name,type='surface_intersection',body=n,triangle_pairs=len(hits)))
    v,t,_=surfaces['Overnight ladder preview only'];ladder=BVHTree.FromPolygons(v,t,all_triangles=True)
    for n in hand_distance:
        p=rig.matrix_world@rig.pose.bones[n].head;hand_distance[n].append(ladder.find_nearest(p)[3])
    if f%30==0:print('SHEATH_CONTACT_CHECK',f,flush=True)
sc.frame_set(0);bpy.context.view_layer.update()
scab=bpy.data.objects[names[1]];sword=props[0];relative=scab.matrix_world.inverted()@sword.matrix_world
blade=[relative@sword.data.vertices[i].co for i in sorted(set(v for p in sword.data.polygons if p.material_index==0 for v in p.vertices))]
inside=[p for p in blade if p.z>.0775]
record('native_checks.json',dict(candidate_sha256=r['candidate_sha256'],frame_count=145,props=names,body_surfaces=list(surfaces),issues=issues,geometry_clear=not issues,minimum_prop_z=minimum,hand_head_distance_to_ladder_m=hand_distance,sword_blade_in_sheath_frame=dict(min=[min(p[i] for p in inside) for i in range(3)],max=[max(p[i] for p in inside) for i in range(3)],sample_count=len(inside)),author_review='pending',limits='Full integer-frame evaluated triangles including actual rendered cloth thickness. Blade/scabbard mutual containment intentional and not included. Suspension-to-belt contact is reported if present. Hand-head nearest surface distances describe motion only, not a palm/rung grip or anatomy certification. All contacts require visual interpretation.'))
print('CHECKS_READY',len(issues),flush=True)
