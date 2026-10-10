"""Explicit initial triangles: identical surfaces for cloth collision and rendering."""
import bpy,numpy as np,hashlib

def triangulate_initial_cloth(cloth,cl):
    old=cloth.data;old.calc_loop_triangles()
    before={key.name:np.empty((len(old.vertices),3),dtype=np.float32) for key in old.shape_keys.key_blocks}
    metadata={}
    for key in old.shape_keys.key_blocks:
        key.data.foreach_get('co',before[key.name].ravel())
        metadata[key.name]=dict(value=key.value,slider_min=key.slider_min,slider_max=key.slider_max,interpolation=key.interpolation,relative=key.relative_key.name,vertex_group=key.vertex_group)
    action=old.shape_keys.animation_data.action;rest_name=cl.settings.rest_shape_key.name
    group=cloth.vertex_groups[cl.settings.vertex_group_mass]
    weights={v.index:g.weight for v in old.vertices for g in v.groups if g.group==group.index and g.weight>0}
    assert len(weights)==43 and all(w==1 for w in weights.values())
    triangles=[tuple(t.vertices) for t in old.loop_triangles]
    loop_indices=[tuple(t.loops) for t in old.loop_triangles]
    materials=[old.polygons[t.polygon_index].material_index for t in old.loop_triangles]
    smooth=[old.polygons[t.polygon_index].use_smooth for t in old.loop_triangles]
    uv_layers={layer.name:[tuple(layer.data[i].uv) for indices in loop_indices for i in indices] for layer in old.uv_layers}
    positions=before[rest_name]
    mesh=bpy.data.meshes.new('R14 explicit native-and-render triangle cloth')
    mesh.from_pydata(positions.tolist(),[],triangles);mesh.update()
    for material in old.materials:mesh.materials.append(material)
    for polygon,material,smoothed in zip(mesh.polygons,materials,smooth):polygon.material_index=material;polygon.use_smooth=smoothed
    for name,values in uv_layers.items():
        layer=mesh.uv_layers.new(name=name)
        for point,value in zip(layer.data,values):point.uv=value
    old.use_fake_user=True;cloth.data=mesh
    # Vertex deform data lives on the mesh; restore only the actual audited group.
    for weight in set(weights.values()):group.add([i for i,w in weights.items() if w==weight],weight,'REPLACE')
    for name,points in before.items():
        key=cloth.shape_key_add(name=name);key.data.foreach_set('co',points.ravel())
        for field in ['value','slider_min','slider_max','interpolation','vertex_group']:setattr(key,field,metadata[name][field])
    for name in before:mesh.shape_keys.key_blocks[name].relative_key=mesh.shape_keys.key_blocks[metadata[name]['relative']]
    mesh.shape_keys.animation_data_create().action=action
    cl.settings.rest_shape_key=mesh.shape_keys.key_blocks[rest_name]
    actual_weights={v.index:g.weight for v in mesh.vertices for g in v.groups if g.group==group.index and g.weight>0}
    assert weights==actual_weights
    for name,points in before.items():
        actual=np.empty_like(points);mesh.shape_keys.key_blocks[name].data.foreach_get('co',actual.ravel());assert np.array_equal(actual,points),name
    assert all(len(p.vertices)==3 for p in mesh.polygons) and len(mesh.vertices)==2754 and len(mesh.polygons)==5215
    assert [tuple(p.vertices) for p in mesh.polygons]==triangles
    return mesh,dict(vertices=2754,triangles=5215,all_original_key_positions_exact=True,controller_action_pointer_same=True,weights_exact=True,
        source_triangle_indices_sha256=hashlib.sha256(np.array(triangles,dtype=np.int32).tobytes()).hexdigest(),
        uv_material_corner_mapping_exact=True,
        scope='Initial current mesh triangulation made explicit before physics; no solved frame changes. Same vertices/keys/43 weights/controller, mapped exact per-corner UV and source face materials. Additional interior mesh edges change spring topology; full simulation/contact and visual acceptance required.')
