from pathlib import Path
import bpy, json, hashlib
H=Path(__file__).resolve().parent; R=H.parents[3]
case=json.loads((H/'case.json').read_text(encoding='utf8'))
p=R/case['source'];assert hashlib.sha256(p.read_bytes()).hexdigest()==case['source_sha256']
bpy.ops.wm.open_mainfile(filepath=str(p))
ob=bpy.data.objects[case['helmet_object']]; rows=[]
for i,slot in enumerate(ob.material_slots):
    m=slot.material;nodes=[]
    for n in m.node_tree.nodes:
        row={'name':n.name,'type':n.bl_idname,'image':n.image.name if n.type=='TEX_IMAGE' and n.image else None}
        if n.type=='VALTORGB':row['ramp']=[{'position':e.position,'color':list(e.color)} for e in n.color_ramp.elements]
        row['inputs']={s.name:s.default_value if isinstance(getattr(s,'default_value',None),(str,int,float,bool)) else list(s.default_value) for s in n.inputs if hasattr(s,'default_value')}
        nodes.append(row)
    rows.append({'slot':i,'material':m.name,'link':slot.link,'nodes':nodes,'links':[(l.from_node.name,l.from_socket.name,l.to_node.name,l.to_socket.name) for l in m.node_tree.links]})
out={'object':ob.name,'vertices':len(ob.data.vertices),'polygons':len(ob.data.polygons),'materials':rows}
(H/'inventory.json').write_text(json.dumps(out,indent=2)+'\n',encoding='utf8')
for row in rows:
    for n in row['nodes']:
        if 'ramp' in n:print('##',row['material'],n['name'],json.dumps(n['ramp']),flush=True)
