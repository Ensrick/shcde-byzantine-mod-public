"""Read-only inventory of the exact equipped review scenes, not old builders."""
import bpy,sys,json,hashlib
from pathlib import Path
O=Path(__file__).resolve().parent; R=O.parents[2]
rows=[]
for folder,name in [('review/upright_rest_r137','relaxed'),('review/equipment_idle_r136','moving_aim_0'),('review/equipment_idle_r136','death')]:
    receipt=R/'art/border_rider'/folder/(name+'_receipt.json')
    rec=json.loads(receipt.read_bytes());p=R/rec['candidate']
    assert hashlib.sha256(p.read_bytes()).hexdigest()==rec['candidate_sha256']
    bpy.ops.wm.open_mainfile(filepath=str(p));s=bpy.context.scene;s.frame_set(rec['frame_range'][0]);bpy.context.view_layer.update()
    obs=[]
    for ob in s.objects:
        if ob.type not in ('MESH','CURVE') or ob.hide_render:continue
        obs.append(dict(name=ob.name,type=ob.type,parent=ob.parent.name if ob.parent else None,location=list(ob.location),materials=[m.name if m else None for m in ob.data.materials],attributes=[a.name for a in ob.data.attributes] if ob.type=='MESH' else [],vertices=len(ob.data.vertices) if ob.type=='MESH' else None,polygons=len(ob.data.polygons) if ob.type=='MESH' else None))
    mats={m for ob in s.objects if ob.type in ('MESH','CURVE') and not ob.hide_render for m in ob.data.materials if m}
    materials=[dict(name=m.name,properties={k:m[k] for k in m.keys()},rgb_nodes=[dict(name=n.name,value=list(n.outputs[0].default_value)) for n in m.node_tree.nodes if n.type=='RGB'],image_nodes=[dict(name=n.name,image=n.image.name if n.image else None) for n in m.node_tree.nodes if n.type=='TEX_IMAGE']) for m in mats if m.use_nodes]
    rows.append(dict(id=name,receipt=receipt.relative_to(R).as_posix(),candidate=rec['candidate'],frame_range=rec['frame_range'],fps=rec['fps'],objects=obs,materials=materials,empties=[dict(name=o.name,parent=o.parent.name if o.parent else None) for o in s.objects if o.type=='EMPTY']))
(O/'inventory.json').write_text(json.dumps(rows,indent=2)+'\n')
print('## exact equipped scene inventory complete',len(rows),flush=True)
