"""Headless Blender inspection only: no edits, saving, evaluation or rendering."""
import bpy
import json
import sys
from pathlib import Path

HERE = Path(__file__).parent
approved = json.loads((HERE / 'D_approved_scene_hashes.json').read_text(encoding='utf-8'))
results = []
for record in approved:
    path = record['path']
    bpy.ops.wm.open_mainfile(filepath=path, load_ui=False, use_scripts=False)
    refs = []
    for image in bpy.data.images:
        if image.source in {'FILE', 'SEQUENCE', 'TILED', 'MOVIE'} and image.filepath:
            refs.append({'kind': 'image', 'name': image.name,
                         'path': bpy.path.abspath(image.filepath, library=image.library),
                         'packed': bool(image.packed_file) or bool(image.packed_files)})
    for library in bpy.data.libraries:
        refs.append({'kind': 'library', 'path': bpy.path.abspath(library.filepath), 'packed': False})
    for o in bpy.data.objects:
        for m in o.modifiers:
            if m.type in {'CLOTH', 'SOFT_BODY'}:
                c = m.point_cache
                refs.append({'kind': 'physics', 'name': o.name,
                             'path': bpy.path.abspath(c.filepath) if c.filepath else '',
                             'disk': c.use_disk_cache, 'baked': c.is_baked})
    results.append({'scene': path, 'references': refs})
(HERE / 'D_scene_dependency_check.json').write_text(json.dumps(results, indent=2), encoding='utf-8')
print('INSPECTED_SOURCE_SCENES', len(results), flush=True)
