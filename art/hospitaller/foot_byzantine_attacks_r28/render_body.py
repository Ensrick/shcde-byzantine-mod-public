"""Production-material body review, optionally exposing both complete arm chains."""
import sys
from pathlib import Path

diagnostic = '--unobstructed' in sys.argv
if diagnostic:
    sys.argv.remove('--unobstructed')
source = Path(__file__).resolve().parent.parent / 'sword_inspection_idle_r12/render_idle.py'
code = source.read_text()
hide = ("    for obj in scene.objects:\n"
        "        if obj.type=='MESH' and any(word in obj.name.lower() for word in ('cloak','mantle','cape')):\n"
        "            obj.hide_render=True\n")
if diagnostic:
    hide += ("    for name in json.loads(scene['r9_shields'])['templar_heater']['objects']+['R6 shield | templar_heater | Handle','R6 shield | templar_heater | Strap']:\n"
             "        bpy.data.objects[name].hide_render=True\n")
edits = {
    "r['garments']=[dict(display=n) for n in GARMENTS]": "r['garments']=[]",
    '    trimmed=trim_render_scene(scene) if a.trim else None': hide+'    trimmed=trim_render_scene(scene) if a.trim else None',
    'preferences.refresh_devices()': "preferences.get_devices_for_type('OPTIX')",
    "for state in ('clothed','bare'):": "for state in ('bare',):",
    "states=['clothed','bare']": "states=['bare']",
    'duration=8,': "duration=(r['end']-r['start'])/r['fps'],",
}
for before, after in edits.items():
    assert code.count(before) == 1
    code = code.replace(before, after)
namespace = dict(__file__=str(source), __name__='r28_body_render')
exec(compile(code, str(source), 'exec'), namespace)
namespace['main']()
