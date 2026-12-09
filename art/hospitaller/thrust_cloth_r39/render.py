"""Paired R39 views using the established action-review lights and cameras."""
from pathlib import Path
import sys

source = Path(__file__).resolve().parents[1] / 'sword_inspection_idle_r12/render_idle.py'
code = source.read_text(encoding='utf-8')
edits = {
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
}
if '--clothed-only' in sys.argv:
    sys.argv.remove('--clothed-only')
    edits.update({
        "for state in ('clothed','bare'):": "for state in ('clothed',):",
        "states=['clothed','bare']": "states=['clothed']",
    })
if '--show-shoulder' in sys.argv:
    sys.argv.remove('--show-shoulder')
    anchor = '    trimmed=trim_render_scene(scene) if a.trim else None'
    edits[anchor] = """    # Visibility-only diagnostic of the shield-side shoulder.
    board = bpy.data.objects['R9 board | templar_heater']
    for obj in scene.objects:
        if obj == board or obj.name.startswith((
            'R9 board | templar_heater | ', 'R9 support | templar_heater | ',
            'R6 shield | templar_heater | ',
        )):
            obj.hide_render = True
""" + anchor
if '--expose-left-quarter' in sys.argv:
    sys.argv.remove('--expose-left-quarter')
    anchor = "            for view in a.views:"
    edits[anchor] = anchor + """
                # Keep the equipped sword-arm view and expose the left bicep.
                board = bpy.data.objects['R9 board | templar_heater']
                for obj in visible:
                    if obj == board or obj.name.startswith((
                        'R9 board | templar_heater | ', 'R9 support | templar_heater | ',
                        'R6 shield | templar_heater | ',
                    )):
                        obj.hide_render = view == 'quarter'
"""
if '--cape-views' in sys.argv:
    sys.argv.remove('--cape-views')
    edits["rear=(180,.15),left=(90,.15)"] = "rear=(180,.15),rear_quarter=(221,.15),left=(90,.15)"
for old, new in edits.items():
    assert code.count(old) == 1
    code = code.replace(old, new)
exec(compile(code, str(source), 'exec'), dict(__file__=str(source), __name__='__main__'))
