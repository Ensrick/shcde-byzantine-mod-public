"""Freeze bow import ownership before Cycles adds its unrelated Render Result."""
import bpy
KINDS=('meshes','materials','images')


def begin(obj):
    return dict(original=obj.data,baseline={k:{b.as_pointer() for b in getattr(bpy.data,k)} for k in KINDS})


def capture(state):
    state['owned']={k:{b.as_pointer() for b in getattr(bpy.data,k)}-state['baseline'][k] for k in KINDS}
    assert len(state['owned']['meshes'])==4


def restore(obj,state,helper):
    obj.data=state['original']
    for kind in KINDS:
        blocks=getattr(bpy.data,kind)
        for block in [b for b in blocks if b.as_pointer() in state['owned'][kind]]:
            assert block.users==0,('Owned bow block still referenced',kind,block.name,block.users)
            blocks.remove(block)
        current={b.as_pointer() for b in blocks}
        assert not current&state['owned'][kind]
        assert state['baseline'][kind].issubset(current)
    helper._BASE.clear();helper._FRAMED.clear();helper._SWAPPED.clear()
    return True
