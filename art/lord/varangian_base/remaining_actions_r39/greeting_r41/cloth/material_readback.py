"""Exact inherited arm shader and actual greeting assignments; no edits."""
def verify():
    import bpy
    from case_common import c, OWN
    binding=c.read(OWN/'ACTOR_BINDING.json')
    active=binding['active_actions']
    rigs={obj.name for obj in bpy.data.objects if obj.type=='ARMATURE'}
    c.require(rigs==set(active) and len(rigs)==4,'Actual original four-rig greeting inventory differs')
    for rig_name,expected in active.items():
        rig=bpy.data.objects[rig_name]
        actual=rig.animation_data.action if rig.animation_data else None
        if expected is None:
            c.require(actual is None,'Unexpected active greeting/source action:'+rig_name)
        else:
            slot=rig.animation_data.action_slot
            c.require(actual is not None and actual.name==expected['name']
                and (slot.identifier if slot is not None else None)==expected['slot'],
                'Actual saved greeting action/slot differs:'+rig_name)
    scene=bpy.context.scene
    clock=binding['clock']
    c.require((scene.frame_start,scene.frame_end,scene.render.fps,scene.render.fps_base)==
        (clock['frame_start'],clock['frame_end'],clock['fps'],clock['fps_base']),
        'Actual saved greeting scene clock differs')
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
    print('R41 original arm material and actual greeting action/slot/clock read back exact',flush=True)
