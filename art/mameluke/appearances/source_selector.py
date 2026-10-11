"""Resolve approved appearance sources; load only as a headless static art review."""
from pathlib import Path
import json,hashlib
H=Path(__file__).resolve().parent
CATALOG=H/'approved.json'
def sha(path):
    with Path(path).open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def resolve(style,finish,trim):
    data=json.loads(CATALOG.read_text(encoding='utf-8'))
    matches=[r for r in data['appearances'] if (r['armor_style'],r['finish'],r['trim'])==(style,finish,trim)]
    if len(matches)!=1:raise ValueError('Unknown Mameluke appearance: '+str((style,finish,trim)))
    row=matches[0]
    if sha(row['scene'])!=row['scene_sha256']:raise ValueError('Frozen appearance source changed: '+row['scene'])
    return row
def load_for_static_review(style,finish,trim):
    import bpy
    if not bpy.app.background:raise RuntimeError('Use headless Blender for this loader.')
    row=resolve(style,finish,trim)
    bpy.ops.wm.open_mainfile(filepath=row['scene'])
    bpy.context.scene.frame_set(1)
    if style=='scale_mail':
        recipe=H.parent/row['recipe_relative_to_unit']
        if sha(recipe)!=row['recipe_sha256']:raise ValueError('Frozen appearance recipe changed')
        source=json.loads(recipe.read_text(encoding='utf-8'))
        assert source['scene_sha256']==row['scene_sha256']
        bindings=source['registry'][row['palette_key']]['bindings']
        # Only existing object material slots: no geometry, pose or rig operation.
        for r in bindings:
            slot=bpy.data.objects[r['object']].material_slots[r['slot']]
            slot.link='OBJECT';slot.material=bpy.data.materials[r['material']]
        bpy.context.scene['Mameluke_R89_appearance']=row['palette_key']
    bpy.context.view_layer.update()
    return row
if __name__=='__main__':
    import argparse
    p=argparse.ArgumentParser();p.add_argument('--style',choices=['lamellar','scale_mail']);p.add_argument('--finish');p.add_argument('--trim',choices=['gold','silver']);p.add_argument('--list',action='store_true')
    a=p.parse_args()
    if a.list:
        data=json.loads(CATALOG.read_text(encoding='utf-8'))
        for row in data['appearances']:print(row['id'])
    elif a.style and a.finish and a.trim:print(json.dumps(resolve(a.style,a.finish,a.trim),indent=2))
    else:p.error('Use --list or --style/--finish/--trim')
