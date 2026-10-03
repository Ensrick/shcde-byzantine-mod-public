import bpy, json
from pathlib import Path
R=Path(__file__).resolve().parents[4]
O=R/'art/cataphract/review/shield_no_boss_r20'
rec=json.loads((O/'manifest.json').read_text())
bpy.ops.wm.open_mainfile(filepath=str(R/rec['variants'][0]['scene']))
results={}
for name in ['Cataphract_Shield_Team','Cataphract_Chevron_Painted_White_R14','Cataphract_Hoplite_Chi_Rho_Paint_R19']:
 m=bpy.data.materials[name]
 results[name]={'nodes':[{'name':n.name,'type':n.type,'image':n.image.name if n.type=='TEX_IMAGE' and n.image else None,'inputs':{s.name:str(s.default_value) for s in n.inputs if not s.is_linked and hasattr(s,'default_value')}} for n in m.node_tree.nodes], 'links':[(l.from_node.name,l.from_socket.name,l.to_node.name,l.to_socket.name) for l in m.node_tree.links]}
(O/'material_inventory.json').write_text(json.dumps(results,indent=2))
with bpy.data.libraries.load(str(R/'art/vanguard/gear/_source/prepared/kite_shield.blend'),link=False) as (src,dst):dst.meshes=src.meshes
for me in dst.meshes:
 ob=bpy.data.objects.new('R20_Kite_Inventory',me);bpy.context.scene.collection.objects.link(ob)
 results['kite']={'mesh':me.name,'vertices':len(me.vertices),'faces':len(me.polygons),'materials':[m.name for m in me.materials], 'bounds':[[min(v.co[i] for v in me.vertices),max(v.co[i] for v in me.vertices)] for i in range(3)]}
print('## inventory',json.dumps(results['kite']),flush=True)
(O/'material_inventory.json').write_text(json.dumps(results,indent=2))
