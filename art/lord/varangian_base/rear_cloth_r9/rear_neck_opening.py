"""Cut only the identified free nape bridge from the input cloth pattern.

No simulated positions are changed. Preserve all retained UVs, material slots,
pin weights and animated anchor coordinates. Body and donor meshes untouched.
"""
import bpy, numpy as np

def open_nape(cape, cl):
    old = cape.data
    remove_faces = set(range(398, 404))
    orphan = {456, 457, 458}
    expected = [[7,8,456,455],[455,456,232,231],[8,9,457,456],
                [456,457,233,232],[9,10,458,457],[457,458,234,233]]
    assert [list(old.polygons[i].vertices) for i in sorted(remove_faces)] == expected
    kept_faces = [p for p in old.polygons if p.index not in remove_faces]
    used = {i for p in kept_faces for i in p.vertices}
    assert set(range(len(old.vertices))) - used == orphan
    keep = sorted(used); remap = {i:j for j,i in enumerate(keep)}
    vg = cl.settings.vertex_group_mass
    group = cape.vertex_groups[vg]
    assert not any(q.group == group.index and q.weight > .001
                   for i in orphan for q in old.vertices[i].groups)
    old.use_fake_user = True
    old_keys = old.shape_keys
    assert old_keys and cl.settings.rest_shape_key
    rest_name = cl.settings.rest_shape_key.name
    rest_mass = cl.settings.mass * len(old.vertices)
    mesh = bpy.data.meshes.new('R9 native cloak with rear neck opening')
    mesh.from_pydata([old.vertices[i].co[:] for i in keep], [],
                      [[remap[i] for i in p.vertices] for p in kept_faces])
    mesh.update()
    for mat in old.materials: mesh.materials.append(mat)
    for dst, src in zip(mesh.polygons, kept_faces):
        dst.material_index = src.material_index; dst.use_smooth = src.use_smooth
    for layer in old.uv_layers:
        new_layer = mesh.uv_layers.new(name=layer.name)
        for dst, src in zip(mesh.polygons, kept_faces):
            for dl, sl in zip(dst.loop_indices, src.loop_indices):
                new_layer.data[dl].uv = layer.data[sl].uv
    for attr in old.attributes:
        if attr.is_internal or attr.name in ['position','.corner_vert','.edge_verts']: continue
        if attr.domain not in ['POINT','FACE'] or attr.data_type not in ['FLOAT','INT','BOOLEAN']: continue
        new_attr = mesh.attributes.new(attr.name, attr.data_type, attr.domain)
        ids = keep if attr.domain == 'POINT' else [p.index for p in kept_faces]
        for j,i in enumerate(ids): new_attr.data[j].value = attr.data[i].value
    mapping = mesh.attributes.new('R9 original cloth vertex', 'INT', 'POINT')
    for j,i in enumerate(keep): mapping.data[j].value = i
    group_names = [g.name for g in cape.vertex_groups]
    weights = [[(g.group,g.weight) for g in old.vertices[i].groups] for i in keep]
    cape.data = mesh
    # Blender discards vertex-group definitions when replacing this mesh data.
    if not cape.vertex_groups:
        for name in group_names: cape.vertex_groups.new(name=name)
    assert [g.name for g in cape.vertex_groups] == group_names
    for j, entries in enumerate(weights):
        for gi,w in entries: cape.vertex_groups[gi].add([j], w, 'REPLACE')
    new_keys = []
    for src in old_keys.key_blocks:
        dst = cape.shape_key_add(name=src.name)
        coords = np.array([src.data[i].co[:] for i in keep], dtype=np.float32)
        dst.data.foreach_set('co', coords.ravel())
        dst.value=src.value; dst.slider_min=src.slider_min; dst.slider_max=src.slider_max
        dst.interpolation=src.interpolation; dst.mute=src.mute; dst.vertex_group=src.vertex_group
        new_keys.append(dst)
    for src,dst in zip(old_keys.key_blocks,new_keys):
        dst.relative_key = mesh.shape_keys.key_blocks[src.relative_key.name]
    if old_keys.animation_data and old_keys.animation_data.action:
        mesh.shape_keys.animation_data_create()
        mesh.shape_keys.animation_data.action = old_keys.animation_data.action
        mesh.shape_keys.animation_data.action_slot = old_keys.animation_data.action_slot
    cl.settings.rest_shape_key = mesh.shape_keys.key_blocks[rest_name]
    cl.settings.mass = rest_mass / len(mesh.vertices)
    assert len(mesh.vertices)==1000 and len(mesh.polygons)==910
    assert 'sprite_team' in mesh.attributes
    assert abs(cl.settings.mass*len(mesh.vertices)-rest_mass)<1e-6
    return dict(removed_faces=sorted(remove_faces), removed_free_vertices=sorted(orphan),
                retained_original_vertices=keep, pins_unchanged=True,
                total_mass_before=rest_mass, total_mass_after=cl.settings.mass*len(mesh.vertices),
                retained_uvs_materials_shape_keys=True)
