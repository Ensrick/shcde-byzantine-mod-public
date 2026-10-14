"""Native-material body-only motion diagnostic; never show static cloth as baked."""
import sys
from pathlib import Path

source = Path(__file__).resolve().parent.parent / 'sword_inspection_idle_r12/render_idle.py'
code = source.read_text()
changes = {
    "r['garments']=[dict(display=n) for n in GARMENTS]": "r['garments']=[]",
    "    trimmed=trim_render_scene(scene) if a.trim else None":
        "    for obj in scene.objects:\n"
        "        if obj.type=='MESH' and any(word in obj.name.lower() for word in ('cloak','mantle','cape')):\n"
        "            obj.hide_render=True\n"
        "    trimmed=trim_render_scene(scene) if a.trim else None",
    'preferences.refresh_devices()': "preferences.get_devices_for_type('OPTIX')",
    "for state in ('clothed','bare'):": "for state in ('bare',):",
    "states=['clothed','bare']": "states=['bare']",
    'duration=8,': "duration=(r['end']-r['start'])/r['fps'],",
}
for before, after in changes.items():
    assert code.count(before) == 1, before
    code = code.replace(before, after)
namespace = dict(__file__=str(source), __name__='r27_native_motion_review')
exec(compile(code, str(source), 'exec'), namespace)
namespace['main']()
