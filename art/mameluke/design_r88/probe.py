from pathlib import Path
import bpy, json, sys
H=Path(__file__).resolve().parent
sys.path.insert(0,str(H));import guard as g
I=json.loads((H/'intake.json').read_text(encoding='utf-8'))
result={}
for label,path,expected in [('cataphract',I['cataphract_scene'],I['cataphract_sha256']),
                            ('mameluke',I['source_scene'],I['source_sha256'])]:
    assert g.sha(path)==expected
    bpy.ops.wm.open_mainfile(filepath=path);s=bpy.context.scene;s.frame_set(1);bpy.context.view_layer.update()
    rig=bpy.data.objects['Shared_Humanoid_CC0_Rig']
    row=dict(scene=path,sha256=expected,rest=g.rest(rig),rig_world=[list(r) for r in rig.matrix_world],visible=[])
    for o in s.objects:
        if o.type!='MESH' or o.hide_render or o.hide_get() or o.name=='Ground':continue
        mats=[sl.material.name if sl.material else None for sl in o.material_slots]
        if o.name in I['body_objects'] or any(t in o.name for t in ['Armor','Coverage','Closure','Body_CC0']):
            row['visible'].append(dict(object=o.name,vertices=len(o.data.vertices),geometry=g.geo(o),materials=mats,
                uv=[l.name for l in o.data.uv_layers],parent=o.parent.name if o.parent else None,
                basis=[list(r) for r in o.matrix_basis],inverse=[list(r) for r in o.matrix_parent_inverse],
                modifiers=[(m.name,m.type,m.show_render) for m in o.modifiers]))
    if label=='cataphract':
        row['body']={n:dict(geometry=g.geo(bpy.data.objects[n]),materials=[g.material(sl.material) for sl in bpy.data.objects[n].material_slots]) for n in I['body_objects']}
        row['horse_materials']={n:g.material(bpy.data.materials[n]) for n in I['horse_materials']}
    result[label]=row;print('## source probe',label,flush=True)
result['rest_exact']=result['cataphract']['rest']==result['mameluke']['rest']
(H/'source_probe.json').write_text(json.dumps(result,indent=2),encoding='utf-8')
print('## exact shared rest rig',result['rest_exact'],flush=True)
