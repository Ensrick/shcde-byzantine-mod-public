"""Attach baked world-space dig props to the same facing root as the actor.

Keep every original transform action/key intact. Parent-inverse binding preserves
the reviewed native orientation and makes table rotations move body and props
together. This is render-session adaptation only; never save over source.
"""
import bpy

PROPS = ['Vanguard_Kite_Shield', 'B3_Shovel'] + [f'R47_Dirt_Grain_{i:02}' for i in range(14)]

def belongs_to(obj, root):
    while obj:
        if obj == root: return True
        obj = obj.parent
    return False

def bind(table):
    bpy.context.view_layer.update()
    inverse = table.matrix_world.inverted()
    changed = []
    for name in PROPS:
        ob = bpy.data.objects[name]
        if belongs_to(ob, table): continue
        assert ob.parent is None, ('unresolved foreign prop hierarchy', name, ob.parent.name)
        original = ob.matrix_world.copy()
        basis = ob.matrix_basis.copy()
        ob.parent = table
        ob.parent_type = 'OBJECT'; ob.parent_bone = ''
        ob.matrix_parent_inverse = inverse
        ob.matrix_basis = basis
        bpy.context.view_layer.update()
        error = max(abs(ob.matrix_world[i][j]-original[i][j]) for i in range(4) for j in range(4))
        assert error < 2e-5, ('facing binding changed native pose', name, error)
        changed.append(name)
    return changed
