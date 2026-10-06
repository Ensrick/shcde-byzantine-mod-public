"""Inspect current forepart/neck controls and hood material without editing."""
import json
import sys
from pathlib import Path
import bpy

source, output = map(Path, sys.argv[sys.argv.index('--')+1:][:2])
bpy.ops.wm.open_mainfile(filepath=str(source))
receipt = json.loads((source.parent/'build_receipt.json').read_text())
o = bpy.data.objects[receipt['new_object']]
rows = [[list(o.matrix_world@o.data.vertices[i].co) for i in ring]
        for ring in receipt['body_ring_ids']]
hood = bpy.data.objects['Crusader R3 | poll brow cheek cloth hood']
result = {'body_rows': rows, 'neck_vertices':
          [list(o.matrix_world@v.co) for v in o.data.vertices[:receipt['retained_upper_neck_vertices']]],
          'hood_materials': [{'name': m.name, 'nodes':
             [{'name': n.name, 'type': n.type, 'inputs':
               {s.name: list(s.default_value) if hasattr(s.default_value, '__len__') else s.default_value
                for s in n.inputs if hasattr(s, 'default_value') and
                isinstance(s.default_value, (int,float,str)) or
                hasattr(s, 'default_value') and type(s.default_value).__name__=='bpy_prop_array'}}
              for n in m.node_tree.nodes], 'links':
              [[l.from_node.name,l.from_socket.name,l.to_node.name,l.to_socket.name]
               for l in m.node_tree.links]} for m in hood.data.materials],
          'objects': [{'name': x.name, 'type': x.type} for x in bpy.context.scene.objects]}
output.parent.mkdir(parents=True, exist_ok=True)
output.write_text(json.dumps(result, indent=2))
print('R5 source inspected', len(rows), len(result['neck_vertices']), flush=True)
