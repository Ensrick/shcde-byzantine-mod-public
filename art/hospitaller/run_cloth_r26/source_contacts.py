"""Independent native collision objects retaining the actual evaluated source."""
import bpy


def create(source,collection,outer=.003):
    assert not any(m.type=='CLOTH' and m.show_viewport for m in source.modifiers)
    obj=source.copy()
    obj.name='R26 | actual contact '+source.name
    collection.objects.link(obj)
    obj.hide_render=True
    obj.hide_viewport=False
    obj.hide_set(False)
    collision=next((m for m in obj.modifiers if m.type=='COLLISION'),None)
    if collision is None:
        collision=obj.modifiers.new('R26 | actual source contact','COLLISION')
    collision.show_viewport=collision.show_render=True
    obj.collision.thickness_outer=outer
    obj.collision.thickness_inner=.003
    obj.collision.cloth_friction=.2
    obj.collision.use_culling=False
    obj.collision.use_normal=True
    return obj
