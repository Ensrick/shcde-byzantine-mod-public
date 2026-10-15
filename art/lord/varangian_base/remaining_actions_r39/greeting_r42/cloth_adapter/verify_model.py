"""Read actual new action/slot/visibility/clock; never edit fingers or materials."""
def verify(c, stage):
    import bpy
    binding = c.read(c.R42_CASE / 'ACTOR_BINDING.json')
    rigs = {o.name for o in bpy.data.objects if o.type == 'ARMATURE'}
    c.require(len(rigs) == 4 and set(binding['active_actions']) <= rigs, 'Original four rigs required')
    for name, expected in binding['active_actions'].items():
        obj = bpy.data.objects[name]; actual = obj.animation_data.action if obj.animation_data else None
        if expected is None:
            c.require(actual is None, 'Unexpected active action:' + name)
        else:
            slot = obj.animation_data.action_slot
            c.require(actual is not None and actual.name == expected['name']
                      and (slot.identifier if slot is not None else None) == expected['slot'],
                      'Actual saved action/slot differs:' + name)
    scene = bpy.context.scene; clock = binding['clock']
    c.require((scene.frame_start, scene.frame_end, scene.render.fps, scene.render.fps_base) ==
              (clock['frame_start'], clock['frame_end'], clock['fps'], clock['fps_base']), 'Actual actor clock differs')
    visible = {o.name for o in bpy.data.objects if o.type == 'MESH'
               and not o.hide_render and not o.hide_viewport and not o.hide_get()}
    expected = set(binding['visible_meshes'])
    if stage == 'saved_audit':
        extra = visible - expected
        c.require(expected <= visible and len(extra) == 1
                  and all(bpy.data.objects[n].get('raw_native_cloth', False) for n in extra),
                  'Saved actor must retain exact forty source surfaces plus one actual fresh cape')
    else:
        c.require(visible == expected, 'Actual forty-mesh unarmed actor inventory differs')
    c.require('Lord_Mace' not in visible, 'Mace must remain hidden for this action')
