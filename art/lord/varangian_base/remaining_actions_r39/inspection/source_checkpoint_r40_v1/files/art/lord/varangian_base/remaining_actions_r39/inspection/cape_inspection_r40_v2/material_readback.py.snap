"""Cheap exact saved shader parameter readback; no material/geometry edits."""
def verify():
    import bpy
    name='Lord_R40_Arm_Scale_Worn_Gold';material=bpy.data.materials[name]
    arms=[f'Lord_R30_Scale_{part}_{side}' for part in ('shoulder','upper','lower') for side in ('l','r')]
    assert all(len(bpy.data.objects[n].material_slots)==1 and bpy.data.objects[n].material_slots[0].material==material for n in arms)
    nodes,links=material.node_tree.nodes,material.node_tree.links
    gold=nodes['Gold on original metallic map'];assert gold.blend_type=='MULTIPLY'
    assert max(abs(a-b) for a,b in zip(gold.inputs[2].default_value,[1.8,1.25,.16,1.]))<1e-6
    lift=nodes['R40 metal-masked original roughness lift']
    assert lift.bl_idname=='ShaderNodeMath' and lift.operation=='MULTIPLY_ADD' and lift.use_clamp
    assert abs(lift.inputs[1].default_value-.14)<1e-6
    metal=nodes['Original donor metallic'];rough=nodes['Original donor roughness'];bsdf=nodes['Principled BSDF']
    assert [(l.from_node,l.from_socket) for l in links if l.to_socket==lift.inputs[0]]==[(metal,metal.outputs['Color'])]
    assert [(l.from_node,l.from_socket) for l in links if l.to_socket==lift.inputs[2]]==[(rough,rough.outputs['Color'])]
    assert [(l.from_node,l.from_socket) for l in links if l.to_socket==bsdf.inputs['Roughness']]==[(lift,lift.outputs[0])]
    print('R40 saved arm material values/mask/roughness links read back exact',flush=True)
