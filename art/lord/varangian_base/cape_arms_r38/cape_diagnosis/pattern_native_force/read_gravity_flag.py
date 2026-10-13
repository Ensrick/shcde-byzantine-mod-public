"""Headless saved-scene settings read only: no frame/evaluation advance or save."""
from pathlib import Path
import json
import sys
import hashlib
import bpy

sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()
out = Path(sys.argv[-1]); assert not out.exists()
inputs = [Path(bpy.data.filepath), Path('C:/CodexArtBackups/lord-varangian/boot_gold_r34/candidate/Lord_R34_Gold_Boot_Splints.blend')]
expected = ['33d6584de44f34f1c5f1a95ccf9d529340d73b5240117ac257d48156e84d1c04',
            '5cb2f6f0f20a20b11ae9daa0dc6070066196f43e35075b64737ecedd3a760fe4']
before = {str(p): sha(p) for p in inputs}
assert list(before.values()) == expected
reports = []
for index, path in enumerate(inputs):
    if index: bpy.ops.wm.open_mainfile(filepath=str(path))
    scene = bpy.context.scene; start_frame = [scene.frame_current, scene.frame_subframe]
    report = {'source': str(path), 'sha256': sha(path), 'scene': scene.name,
        'use_gravity': bool(scene.use_gravity), 'gravity': list(scene.gravity),
        'fps': scene.render.fps, 'fps_base': scene.render.fps_base,
        'frame_map_old': scene.render.frame_map_old, 'frame_map_new': scene.render.frame_map_new,
        'unit_scale_length': scene.unit_settings.scale_length,
        'loaded_frame': start_frame,
        'cloth_modifiers': [{'object': ob.name, 'modifier': mod.name,
                            'show_viewport': mod.show_viewport, 'show_render': mod.show_render}
                           for ob in bpy.data.objects for mod in ob.modifiers if mod.type == 'CLOTH']}
    assert start_frame == [scene.frame_current, scene.frame_subframe]
    reports.append(report)
after = {str(p): sha(p) for p in inputs}; assert before == after
result = {'status': 'SAVED SCENE FLAGS READ ONLY; no simulation or evaluation advance',
          'blender_version': bpy.app.version_string, 'recipe_sha256': sha(__file__),
          'sources_before': before, 'sources_after': after, 'scenes': reports,
          'frame_advances': 0, 'explicit_depsgraph_updates': 0, 'native_cloth_solves_requested': 0,
          'source_saves': 0, 'limits': 'Reads saved flags only. Native builder temporarily sets gravity/fps and effector weights; no runtime substep forces measured.'}
out.parent.mkdir(parents=True, exist_ok=True); out.write_text(json.dumps(result, indent=2) + '\n', encoding='utf-8')
print('R38_GRAVITY_FLAGS', json.dumps(result), flush=True)
