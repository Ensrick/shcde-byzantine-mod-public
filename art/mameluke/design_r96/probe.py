"""Read actual approved lamellar material recipes, not the recreated R89 table."""
from pathlib import Path
import bpy,json,sys
H=Path(__file__).resolve().parent
sys.path.insert(0,str(H.parent/'design_r93'))
import fit
source=json.loads((H.parent/'design_r41/manifest.json').read_text())
rows=[]
def node(n):
    return dict(name=n.name,type=n.bl_idname,
        inputs=[dict(index=i,name=s.name,value=fit.g.value(getattr(s,'default_value',None)),
                     links=[dict(node=l.from_node.name,socket=l.from_socket.identifier) for l in s.links]) for i,s in enumerate(n.inputs)],
        settings={k:fit.g.value(getattr(n,k)) for k in ['operation','blend_type','data_type','interpolation_type','clamp','noise_dimensions','normalize','attribute_name'] if hasattr(n,k)},
        image=n.image.name if hasattr(n,'image') and n.image else None)
for row in source['variants']:
    assert fit.g.sha(row['candidate'])==row['candidate_sha256']
    bpy.ops.wm.open_mainfile(filepath=row['candidate']);bpy.context.scene.frame_set(1);bpy.context.view_layer.update()
    materials={}
    names=['Mameluke_Dark_Metal_Lamellar_R8','Cataphract_R6_Front_Quarter_Armor',
           'Cataphract_Varangian_Bracers_Greaves_Boots_R2','Mameluke_Lower_Helmet_R14','Mameluke_Seljuk_Eagle_Shield_R28',
           'Cataphract_R10_Hind_Leather_Hem']
    for name in names:
        o=bpy.data.objects[name];m=o.material_slots[0].material
        materials[name]=dict(name=m.name,signature=fit.g.material(m),
            nodes=[node(n) for n in m.node_tree.nodes],links=[(l.from_node.name,l.from_socket.identifier,l.to_node.name,l.to_socket.identifier) for l in m.node_tree.links])
    bindings={o.name:[s.material.name if s.material else None for s in o.material_slots] for o in bpy.context.scene.objects
        if o.type in ['MESH','CURVE'] and not o.hide_render}
    rows.append(dict(key=row['finish']+'_'+row['trim'],scene=row['candidate'],sha256=row['candidate_sha256'],materials=materials,visible_bindings=bindings))
    print('## R96 actual lamellar source',rows[-1]['key'],flush=True)
dest=H/'lamellar_source_audit.json';assert not dest.exists()
dest.write_text(json.dumps(dict(sources=rows,saved=False),indent=2))
print('## R96 all ten actual approved lamellar material graphs captured',flush=True)
