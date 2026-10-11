from pathlib import Path
import sys,json,bpy
H=Path(__file__).resolve().parent
sys.path[:0]=[str(H.parent/'design_r93')]
import fit
S=json.loads((H.parent/'design_r96/scene_receipt_v2.json').read_text())
assert fit.g.sha(S['scene'])==S['scene_sha256']
bpy.ops.wm.open_mainfile(filepath=S['scene'])
row=next(r for r in S['registry']['ruddy_gold']['bindings'] if r['object']==fit.TORSO)
m=bpy.data.materials[row['material']]
nodes=[]
for n in m.node_tree.nodes:
    if n.type in ['TEX_IMAGE','BSDF_PRINCIPLED'] or n.name.startswith('R88'):
        nodes.append(dict(name=n.name,type=n.type,image=n.image.name if n.type=='TEX_IMAGE' and n.image else None,
            inputs=[dict(name=s.name,value=list(s.default_value) if not isinstance(s.default_value,(int,float,str)) else s.default_value,
                links=[dict(node=l.from_node.name,socket=l.from_socket.name) for l in s.links]) for s in n.inputs if hasattr(s,'default_value')]))
(H/'probe.json').write_text(json.dumps(dict(body=row,nodes=nodes,links=[(l.from_node.name,l.from_socket.name,l.to_node.name,l.to_socket.name) for l in m.node_tree.links]),indent=2))
print('## R97 raw source nodes identified',flush=True)
