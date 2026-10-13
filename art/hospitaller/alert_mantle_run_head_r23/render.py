"""Native material review; no saved source, motion or lighting changes."""
import sys
from pathlib import Path

closeup = '--closeup' in sys.argv
if closeup:
    sys.argv.remove('--closeup')
source=Path(__file__).resolve().parent.parent/'sword_inspection_idle_r12/render_idle.py'
code=source.read_text()
changes={
    'preferences.refresh_devices()': "preferences.get_devices_for_type('OPTIX')",
    'duration=8,': "duration=(r['end']-r['start'])/r['fps'],",
}
if closeup:
    changes.update({
        'camera.data.ortho_scale=8.8': 'camera.data.ortho_scale=5.2',
        'target=Vector((0,-.25,2.7))': 'target=Vector((0,-.25,3.2))',
        "for state in ('clothed','bare'):": "for state in ('clothed',):",
        "states=['clothed','bare']": "states=['clothed']",
        'ortho_scale=8.8,':'ortho_scale=5.2,',
    })
    assert code.count('round(a.size*1.2)')==3
    code=code.replace('round(a.size*1.2)','round(a.size*.77)')
for before,after in changes.items():
    assert code.count(before)==1,before
    code=code.replace(before,after)
ns=dict(__file__=str(source),__name__='r23_native_review')
exec(compile(code,str(source),'exec'),ns)
ns['main']()
