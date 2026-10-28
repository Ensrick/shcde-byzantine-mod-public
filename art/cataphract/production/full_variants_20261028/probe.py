"""Read-only native inventory before choosing a bounded sprite representation."""
from pathlib import Path
import bpy,sys,json,hashlib
import numpy as np
from mathutils import Matrix
H=Path(__file__).resolve().parent;R=H.parents[3];W=R/'_work/cataphract-full-variants-20261028'
sys.path[:0]=[str(H.parent/'first_test_20261022')]
import source_fit as sf
n=sf.n;inp=n.read(H/'inputs.json');result={'shields':[],'horse_materials':[]}
def signature(ob,anchor):
    mesh=ob.data;inv=anchor.matrix_world.inverted()@ob.matrix_world
    return n.c.digest({'xyz':[[round(float(x),5) for x in inv@v.co] for v in mesh.vertices],'polygons':[list(p.vertices) for p in mesh.polygons],'uv':{u.name:[[round(float(x),6) for x in d.uv] for d in u.data] for u in mesh.uv_layers}})
for v in inp['shields']:
    bpy.ops.wm.read_factory_settings(use_empty=True)
    with bpy.data.libraries.load(str(R/v['library']),link=False) as (a,b):b.objects=list(a.objects)
    for o in b.objects:bpy.context.scene.collection.objects.link(o);o.hide_set(False)
    bpy.context.view_layer.update();anchor=next(o for o in b.objects if o.type=='EMPTY')
    parts=[o for o in b.objects if o.type=='MESH']
    result['shields'].append(dict(key=v['key'],shape=v['shape'],parts=[dict(name=o.name,geometry=signature(o,anchor),vertices=len(o.data.vertices),slots=[dict(name=m.name,team=bool(m.get('team_colour')),nodes=len(m.node_tree.nodes) if m.use_nodes else 0) for m in o.data.materials]) for o in parts]))
    print('## native geometry inventory',v['key'],flush=True)
for v in inp['coats']:
    sf.opened(R/v['scene'],v['sha256'])
    sys.path.insert(0,str(R/'art/horse/kenchoo_coats'))
    from apply_coat import BODY
    body=bpy.data.objects[BODY]
    m=body.data.materials[0]
    result['horse_materials'].append(dict(coat=v['key'],body=body.name,material=m.name,graph=n.graph(m),attributes=[a.name for a in body.data.attributes],nodes=[dict(name=x.name,type=x.type) for x in m.node_tree.nodes]))
    print('## native horse material inventory',v['key'],flush=True)
refs=sf.references();item=next(v for v in inp['actions'] if v['action']=='mace_rest');update,actions,finger,changed=sf.prepare(item,refs,False)
result['rest_objects']=[dict(name=o.name,type=o.type,visible=not(o.hide_render or o.hide_get()),slots=[m.name if m else None for m in o.data.materials] if o.type in ['MESH','CURVE'] else [],parent=o.parent.name if o.parent else None,modifiers=[dict(name=m.name,type=m.type,render=m.show_render) for m in o.modifiers]) for o in bpy.context.scene.objects if o.type in ['MESH','CURVE']]
result['finger_sha256']=finger;result['source_actions']=actions
(W/'native_inventory.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf8')
print('## Native inventory complete; no saved scene or motion change',flush=True)
