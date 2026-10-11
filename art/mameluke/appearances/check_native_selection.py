"""Exercise the source selector on real saved Blender files, without saving them."""
from pathlib import Path
import sys,json,bpy,hashlib
H=Path(__file__).resolve().parent
sys.path.insert(0,str(H));import select as appearance
# Avoid the standard-library select module being chosen by a prior import.
import importlib.util
spec=importlib.util.spec_from_file_location('mameluke_appearance',H/'select.py');appearance=importlib.util.module_from_spec(spec);spec.loader.exec_module(appearance)
rows=[]
for style,finish,trim in [('scale_mail','ruddy','gold'),('scale_mail','charcoal','silver'),('scale_mail','blue_grey','gold'),('lamellar','warm','gold'),('lamellar','blue_grey','silver')]:
    row=appearance.load_for_static_review(style,finish,trim)
    assert Path(bpy.data.filepath).resolve()==Path(row['scene']).resolve()
    count=0
    if style=='scale_mail':
        source=json.loads((H.parent/row['recipe_relative_to_unit']).read_text(encoding='utf-8'))
        for r in source['registry'][row['palette_key']]['bindings']:
            slot=bpy.data.objects[r['object']].material_slots[r['slot']]
            assert slot.link=='OBJECT' and slot.material.name==r['material']
            count+=1
        assert json.loads(bpy.context.scene['Mameluke_R97_registry'])==source['registry']
    assert appearance.sha(row['scene'])==row['scene_sha256']
    rows.append(dict(id=row['id'],native_scene_hash_exact=True,selected_existing_slots=count,loaded_without_save=True))
    print('## Real native appearance selection',row['id'],count,flush=True)
dest=H/'native_selection_receipt.json';assert not dest.exists()
dest.write_text(json.dumps(dict(registry_sha256=appearance.sha(H/'approved.json'),actual_saved_scene_selections=rows,
    source_files_unchanged=True,sprites_or_game_written=False,scope='Headless static source selection only, no animation or appearance reapproval.'),indent=2))
