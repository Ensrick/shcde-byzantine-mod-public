"""Paired R39 views using the established action-review lights and cameras."""
from pathlib import Path

source = Path(__file__).resolve().parents[1] / 'sword_inspection_idle_r12/render_idle.py'
code = source.read_text(encoding='utf-8')
for old, new in {
    'camera.data.ortho_scale=8.8': 'camera.data.ortho_scale=11.2',
    'ortho_scale=8.8,': 'ortho_scale=11.2,',
    'target=Vector((0,-.25,2.7))': 'target=Vector((0,-.7,2.7))',
    'duration=8,': "duration=(r['end']-r['start'])/r['fps'],",
    "    cfg=json.loads((ART/'hoplite/sprites/sprite_config.json').read_text())": """
    if a.trim:
        # Old motion banks have fake users. Drop unused data only in this process.
        for collection in (bpy.data.actions, bpy.data.images, bpy.data.materials,
                           bpy.data.meshes, bpy.data.shape_keys, bpy.data.node_groups):
            for item in collection:
                item.use_fake_user = False
        bpy.data.orphans_purge(do_recursive=True)
        for image in bpy.data.images:
            if image.source != 'FILE' or image.type != 'IMAGE':
                continue
            width, height = image.size
            if max(width, height) > 1024:
                ratio = 1024 / max(width, height)
                image.scale(max(1, round(width*ratio)), max(1, round(height*ratio)))
                print('REVIEW TEXTURE', image.name, (width, height), tuple(image.size), flush=True)
    cfg=json.loads((ART/'hoplite/sprites/sprite_config.json').read_text())""",
}.items():
    assert code.count(old) == 1
    code = code.replace(old, new)
exec(compile(code, str(source), 'exec'), dict(__file__=str(source), __name__='__main__'))
