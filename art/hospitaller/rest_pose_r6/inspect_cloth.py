"""Identify preserved clean garment seeds and exact high neckline selections."""
import argparse
import json
import sys
from pathlib import Path

import bpy
from mathutils import Vector


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--source',type=Path,required=True)
    parser.add_argument('--out',type=Path,required=True)
    args=parser.parse_args(sys.argv[sys.argv.index('--')+1:])
    bpy.ops.wm.open_mainfile(filepath=str(args.source),load_ui=False,use_scripts=False)
    bpy.context.scene.frame_set(270)
    result={}
    for obj in bpy.data.objects:
        if obj.type!='MESH' or not any(w in obj.name.lower() for w in ('cape','cloak','mantle')):
            continue
        points=[obj.matrix_world@v.co for v in obj.data.vertices]
        groups={g.name:g.index for g in obj.vertex_groups if 'pin' in g.name.lower()}
        pins={}
        for name,index in groups.items():
            selected=[v.index for v in obj.data.vertices if any(g.group==index and g.weight>.75 for g in v.groups)]
            if selected:
                top=max(points[i].z for i in selected)
                high=[i for i in selected if points[i].z>top-.15]
                pins[name]=dict(vertices=len(selected),high_vertices=len(high),top_z=top,
                               high_center=list(sum((points[i] for i in high),Vector())/len(high)))
        result[obj.name]=dict(vertices=len(points),parent=obj.parent.name if obj.parent else None,
            bone_parent=obj.parent_bone,bounds=[[min(p[i] for p in points) for i in range(3)],
                                              [max(p[i] for p in points) for i in range(3)]],
            modifiers=[dict(type=m.type,active=m.show_viewport) for m in obj.modifiers],pins=pins)
    args.out.write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps(result),flush=True)


if __name__=='__main__':
    main()
