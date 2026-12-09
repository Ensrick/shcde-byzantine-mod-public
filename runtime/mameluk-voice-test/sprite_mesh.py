"""Derive a lighter render mesh while keeping the animation and original asset."""
import bpy


def prepare(meshes, cached):
    copied = {}
    report = []
    for obj in meshes:
        if obj.type != 'MESH' or obj.hide_render or not obj.visible_camera:
            continue
        data = obj.data
        data.calc_loop_triangles()
        triangles = len(data.loop_triangles)
        detail = next((modifier for modifier in obj.modifiers if modifier.type == 'SUBSURF'
                       and modifier.subdivision_type == 'SIMPLE' and modifier.show_render), None)
        if detail is not None:
            # SIMPLE multiplies geometry without smoothing the visible surface.
            # Some downstream deformation/UV modifiers need its samples.
            if obj.modifiers[-1] == detail and data.shape_keys is None:
                detail.show_render = False
                detail.show_viewport = False
                report.append(dict(object=obj.name, base=triangles, operation='remove terminal simple subdivision'))
        if obj in cached or data.shape_keys is not None or triangles < 12000:
            continue
        # The compared high-cost rigid equipment has predictable collapse
        # time. Weighted armor and disconnected cloth/scale assemblies have
        # a different cost and require independent deformation validation.
        if not any(role in obj.name.lower() for role in ('lower_helmet', 'helmet_rim_wrap', 'seljuk_eagle_shield')):
            continue
        # Keep thin fittings, fists and faces at original resolution. This also
        # protects native palm contacts and weapon silhouettes.
        if any(x in obj.name.lower() for x in ('head', 'face', 'beard', 'hand', 'finger', 'arrow',
                                                'sabre', 'sword', 'lance', 'bow', 'blood', 'rein')):
            continue
        if any(mod.type not in {'ARMATURE', 'SUBSURF'} for mod in obj.modifiers):
            continue
        if data not in copied:
            proxy = bpy.data.objects.new('Mameluk bind proxy', data)
            bpy.context.scene.collection.objects.link(proxy)
            try:
                print(f'Simplifying {obj.name}: {triangles} source triangles', flush=True)
                for group in obj.vertex_groups:
                    proxy.vertex_groups.new(name=group.name)
                collapse = proxy.modifiers.new('Native sprite geometry', 'DECIMATE')
                collapse.ratio = max(.18, 7000 / triangles)
                collapse.use_collapse_triangulate = True
                graph = bpy.context.evaluated_depsgraph_get()
                light = bpy.data.meshes.new_from_object(proxy.evaluated_get(graph), preserve_all_data_layers=True, depsgraph=graph)
                light.calc_loop_triangles()
                if not 0 < len(light.loop_triangles) < triangles:
                    bpy.data.meshes.remove(light)
                    continue
                assert list(light.uv_layers.keys()) == list(data.uv_layers.keys()), obj.name
                copied[data] = light
            finally:
                bpy.data.objects.remove(proxy, do_unlink=True)
        material_bindings = [(slot.link, slot.material) for slot in obj.material_slots]
        obj.data = copied[data]
        assert len(obj.material_slots) == len(material_bindings)
        for slot, (link, material) in zip(obj.material_slots, material_bindings):
            slot.link = link
            slot.material = material
        report.append(dict(object=obj.name, source=triangles, result=len(obj.data.loop_triangles),
                           operation='decimate bind mesh once'))
    return report
