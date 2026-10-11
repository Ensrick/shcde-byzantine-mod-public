"""Make surface detail part of native collisions, not a post-cloth shrink stage."""
import bpy


def prepare_simulation_mesh(obj):
    before=len(obj.data.vertices)
    removed=[]
    for modifier in list(obj.modifiers):
        if modifier.type in ('SMOOTH','SUBSURF'):
            removed.append(dict(name=modifier.name,type=modifier.type))
            obj.modifiers.remove(modifier)
    assert obj.data.shape_keys is None
    subdivision=obj.modifiers.new('R17 | collision-resolution subdivision','SUBSURF')
    subdivision.levels=subdivision.render_levels=1
    with bpy.context.temp_override(object=obj,active_object=obj):
        while list(obj.modifiers).index(subdivision)>0:
            bpy.ops.object.modifier_move_up(modifier=subdivision.name)
        bpy.ops.object.modifier_apply(modifier=subdivision.name)
    assert len(obj.data.vertices)>before*3
    record=dict(original_vertices=before,simulation_vertices=len(obj.data.vertices),
        subdivision_levels=1,removed_post_smoothing=removed,
        scope='New garment copy only; subdivided UVs/vertex groups before native cloth, no post-cloth smoothing.')
    print('NATIVE SIMULATION MESH PREPARED',obj.name,record,flush=True)
    return record
