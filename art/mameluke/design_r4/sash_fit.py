"""One source-relative correction: snug folded waist wrap, fuller at hips."""
import bpy, json, math, sys
from pathlib import Path
from mathutils import Vector
from mathutils.bvhtree import BVHTree
HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parents[2]/'art/tools'))
import gear_kit as gk

def apply(armor_name='Mameluke_Original_Lamellar_Leather_R3'):
    armor = bpy.data.objects[armor_name]
    old = bpy.data.objects['Mameluke_Broad_Folded_Cloth_Wrap_R2']
    selection = json.loads((HERE/'sash_body_selection.json').read_text())
    ids = set(selection['vertices'])
    assert len(ids) == selection['selected_vertices'] == 1065
    me = armor.data
    me.calc_loop_triangles()
    tris = [list(t.vertices) for t in me.loop_triangles if set(t.vertices) <= ids]
    assert tris and len(old.data.vertices) == 144 * 33
    # Fit the actual seated outer surface: torso and pelvis weights differ,
    # so their rest-frame clearance is not sufficient in the mounted pose.
    proxy=armor.copy();proxy.data=armor.data.copy()
    proxy.name='Temporary_Sash_Body_Envelope';bpy.context.scene.collection.objects.link(proxy)
    keep=proxy.vertex_groups.new(name='Only_Chest_Waist_Envelope')
    keep.add(sorted(ids),1,'REPLACE');mask=proxy.modifiers.new('Only_Chest_Waist_Envelope','MASK');mask.vertex_group=keep.name
    proxy.hide_render=True;bpy.context.view_layer.update()
    tree=gk.world_bvh(proxy)
    rig=next(mod.object for mod in old.modifiers if mod.type=='ARMATURE')
    pelvis=rig.pose.bones['pelvis']
    posed=rig.matrix_world @ pelvis.matrix @ pelvis.bone.matrix_local.inverted() @ rig.matrix_world.inverted() @ old.matrix_world
    inverse=posed.inverted()
    wrap = old.copy()
    wrap.data = old.data.copy()
    wrap.name = 'Mameluke_Fitted_Tapered_Sash_R4'
    bpy.context.scene.collection.objects.link(wrap)
    wrap.hide_render = False
    wrap.hide_set(False)
    old.hide_render = True
    old.hide_set(True)
    coords = [v.co.copy() for v in old.data.vertices]
    center = Vector(tuple((min(v[k] for v in coords) + max(v[k] for v in coords))/2 for k in range(3)))
    samples = []
    misses = []
    radii = []
    # Cast from outside: the inner lining must not be mistaken for the
    # external armor envelope when several surfaces cross one radial ray.
    for j in range(33):
        row = []
        for i in range(144):
            a = i / 144 * math.tau
            direction = Vector((math.cos(a), math.sin(a), 0))
            origin = Vector((center.x, center.y, coords[j*144+i].z))
            world_axis=posed.to_3x3() @ direction
            world_origin=posed @ origin
            hit = tree.ray_cast(world_origin + world_axis*.35, -world_axis.normalized(), .35*world_axis.length)
            if hit[0] is None:
                misses.append(j*144+i)
                row.append(None)
            else:
                row.append((inverse @ hit[0]-origin).dot(direction))
        radii.append(row)
    # Bridge only tiny mesh seams with adjacent measured samples. Never
    # fall back to an arbitrary old circumference after a failed body ray.
    for j in range(33):
        for i in range(144):
            if radii[j][i] is None:
                neighbors=[radii[j][(i+d)%144] for d in (-2,-1,1,2)
                           if radii[j][(i+d)%144] is not None]
                assert neighbors, (j,i,'No usable armor envelope near seam')
                radii[j][i]=max(neighbors)
    for j in range(33):
        t = j / 32
        for i in range(144):
            index = j * 144 + i
            a = i / 144 * math.tau
            direction = Vector((math.cos(a), math.sin(a), 0))
            origin = Vector((center.x, center.y, coords[index].z))
            # Cloth bridges plate seams instead of tracing their narrow gaps.
            radius = max(radii[jj][(i+di)%144]
                         for jj in range(max(0,j-1),min(33,j+2)) for di in (-1,0,1))
            # Snug upper belt line, broader layered cloth at the hips.
            fullness = .005 + .008 * (1-t)**1.5
            fold = (.0018 + .0032*(1-t)) * math.cos(t*math.pi*10 + .38*math.sin(a*2))
            wrap.data.vertices[index].co = origin + direction * (radius + fullness + fold)
            samples.append({'row': j, 'angle': i, 'body_radius': radius,
                            'cloth_offset': fullness + fold,
                            'old_radius': (coords[index]-origin).length,
                            'new_radius': radius + fullness + fold})
    wrap.data.update()
    bpy.data.objects.remove(proxy,do_unlink=True)
    report = {'selected_vertices': len(coords), 'body_surface_triangles': len(tris),
              'misses': misses, 'fit_frame':'Actual equipped seated chest/waist, mapped back through the unchanged pelvis skin transform',
              'wrap_rest_to_seated_matrix': list(map(list, posed)),
              'rows': [{'row': j,
                        'old_mean_radius_m': sum(x['old_radius'] for x in samples if x['row']==j)/144,
                        'new_mean_radius_m': sum(x['new_radius'] for x in samples if x['row']==j)/144,
                        'offset_range_m': [min(x['cloth_offset'] for x in samples if x['row']==j),
                                           max(x['cloth_offset'] for x in samples if x['row']==j)]}
                       for j in (0, 8, 16, 24, 32)]}
    return wrap, report
