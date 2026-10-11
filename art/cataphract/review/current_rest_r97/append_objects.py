"""Library loading consumes/mutates its assigned list. Keep caller names intact."""
import bpy

def append_objects(path,names,materials=()):
    assert names and all(isinstance(n,str) for n in names)
    with bpy.data.libraries.load(str(path),link=False) as (src,dst):
        dst.objects=list(names)
        dst.materials=list(materials)
    objects=list(dst.objects)
    assert len(objects)==len(names) and all(o is not None for o in objects)
    assert all(isinstance(n,str) for n in names)
    return objects,list(dst.materials)
