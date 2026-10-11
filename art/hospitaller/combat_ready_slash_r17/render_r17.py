"""Native atlas review, retaining R16 materials and explicit garment visibility."""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
source = HERE.parent/'sword_inspection_idle_r12/render_idle.py'
code = source.read_text()
before='preferences.refresh_devices()'
assert code.count(before)==1
code=code.replace(before,"preferences.get_devices_for_type('OPTIX')")
code = code.replace('duration=8,', "duration=(r['end']-r['start'])/r['fps'],")
if '--body-only' in sys.argv:
    sys.argv.remove('--body-only')
    # Only an unobstructed bare anatomy diagnostic at this stage.
    code = code.replace("for state in ('clothed','bare'):", "for state in ('bare',):")
    code = code.replace("states=['clothed','bare']", "states=['bare']")
    code = code.replace("[dict(display=n) for n in GARMENTS]",
        "[dict(display=n) for n in ('R12 | frozen native mantle','R12 | frozen native cloak')]")
namespace = dict(__file__=str(source),__name__='r17_native_renderer')
exec(compile(code,str(source),'exec'),namespace)
namespace['main']()
