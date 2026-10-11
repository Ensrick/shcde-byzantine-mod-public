"""Read-only native R21 close-up; same animation, cloth, materials and lights."""
from pathlib import Path

source = Path(__file__).resolve().parent.parent / 'sword_inspection_idle_r12/render_idle.py'
code = source.read_text()
replacements = {
    'preferences.refresh_devices()': "preferences.get_devices_for_type('OPTIX')",
    'camera.data.ortho_scale=8.8': 'camera.data.ortho_scale=5.2',
    'target=Vector((0,-.25,2.7))': 'target=Vector((0,-.25,3.2))',
    "for state in ('clothed','bare'):": "for state in ('clothed',):",
    "states=['clothed','bare']": "states=['clothed']",
    'duration=8,': "duration=(r['end']-r['start'])/r['fps'],",
    'ortho_scale=8.8,': 'ortho_scale=5.2,',
}
for before, after in replacements.items():
    assert code.count(before) == 1, before
    code = code.replace(before, after)
assert code.count('round(a.size*1.2)') == 3
code = code.replace('round(a.size*1.2)', 'round(a.size*.77)')
namespace = dict(__file__=str(source), __name__='r22_read_only_closeup')
exec(compile(code, str(source), 'exec'), namespace)
namespace['main']()
