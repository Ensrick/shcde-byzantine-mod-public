"""Dispose only identified donor import IDs, with all original IDs protected."""
import bpy
KINDS=('meshes','armatures','materials','node_groups','images','collections')

def inventory():
    return {kind:set(getattr(bpy.data,kind)) for kind in KINDS}

def discard(original):
    pending={kind:set(getattr(bpy.data,kind))-original[kind] for kind in KINDS}
    removed=[]
    # Data dependencies are cleared from users toward their referenced inputs.
    # Do not use a global orphan purge, which could delete old source history.
    while any(pending.values()):
        progress=False
        for kind,items in pending.items():
            for item in list(items):
                if kind=='collections' and not item.all_objects and not item.children:
                    for parent in bpy.data.collections:
                        if item.name in parent.children:parent.children.unlink(item)
                    for scene in bpy.data.scenes:
                        if item.name in scene.collection.children:scene.collection.children.unlink(item)
                if item.users==0:
                    removed.append(dict(kind=kind,name=item.name))
                    items.remove(item)
                    getattr(bpy.data,kind).remove(item)
                    progress=True
        if not progress:
            raise RuntimeError('New donor data still has live references: '+str({kind:[(item.name,item.users) for item in values] for kind,values in pending.items() if values}))
    for kind,protected in original.items():
        if set(getattr(bpy.data,kind))!=protected:
            raise RuntimeError('Original data inventory changed while disposing new donor '+kind)
    return removed
