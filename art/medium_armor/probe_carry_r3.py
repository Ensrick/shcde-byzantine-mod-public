"""Read-only inspection of R2 material/mesh before the bounded R3 edit."""
from pathlib import Path
import bpy,json
HERE=Path(__file__).resolve().parent
bpy.ops.wm.open_mainfile(filepath=str(HERE/'local_blends/medium_chest_shoulders_r2.blend'))
report=[]
for o in bpy.data.objects:
    if o.type!='MESH':continue
    mats=[]
    for m in o.data.materials:
        nodes=[]
        for n in m.node_tree.nodes:
            ins=[]
            for i in n.inputs:
                if i.is_linked:ins.append({'name':i.name,'from':[(l.from_node.name,l.from_socket.name) for l in i.links]})
                elif hasattr(i,'default_value'):
                    v=i.default_value
                    try:v=list(v)
                    except TypeError:pass
                    if isinstance(v,(float,int,str,list)):ins.append({'name':i.name,'value':v})
            nodes.append({'name':n.name,'type':n.type,'inputs':ins,'image':n.image.name if n.type=='TEX_IMAGE' and n.image else None})
        mats.append({'name':m.name,'nodes':nodes})
    report.append({'name':o.name,'verts':len(o.data.vertices),'location':list(o.location),'scale':list(o.scale),'materials':mats})
(HERE/'_work/r3_probe.json').write_text(json.dumps(report,indent=2))
