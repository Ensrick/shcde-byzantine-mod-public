from pathlib import Path
import sys,json,bpy
H=Path(__file__).resolve().parent;sys.path.insert(0,str(H))
import source_selector as appearance
rows=[]
for style,finish,trim in [('scale_mail','ruddy','silver'),('lamellar','ruddy','gold')]:
    row=appearance.load_for_static_review(style,finish,trim)
    assert Path(bpy.data.filepath).resolve()==Path(row['scene']).resolve()
    selected=0
    if style=='scale_mail':
        s=json.loads((H.parent/row['recipe_relative_to_unit']).read_text(encoding='utf-8'))
        for r in s['registry'][row['palette_key']]['bindings']:
            slot=bpy.data.objects[r['object']].material_slots[r['slot']]
            assert slot.link=='OBJECT' and slot.material.name==r['material'];selected+=1
    assert appearance.sha(row['scene'])==row['scene_sha256']
    rows.append(dict(id=row['id'],source_hash_exact=True,selected_existing_slots=selected))
    print('## Current named static loader',row['id'],selected,flush=True)
p=H/'current_loader_receipt.json';assert not p.exists()
p.write_text(json.dumps(dict(module_sha256=appearance.sha(H/'source_selector.py'),check_script_sha256=appearance.sha(__file__),registry_sha256=appearance.sha(H/'approved.json'),actual_native_selections=rows,loaded_without_save=True,installed=False),indent=2))
