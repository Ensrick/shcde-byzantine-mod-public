"""Scoped native Cycles review; no saved source or preference changes."""
import sys
from pathlib import Path

source = Path(__file__).resolve().parent.parent/'sword_inspection_idle_r12/render_idle.py'
code = source.read_text()
assert code.count('preferences.refresh_devices()') == 1
code = code.replace('preferences.refresh_devices()', "preferences.get_devices_for_type('OPTIX')")
assert code.count('duration=8,') == 1
code = code.replace('duration=8,', "duration=(r['end']-r['start'])/r['fps'],")
if '--precloth' in sys.argv:
    before='[dict(display=n) for n in GARMENTS]'
    assert code.count(before)==1
    code=code.replace(before,"[dict(display=n) for n in ('R12 | frozen native mantle','R12 | frozen native cloak')]")
if '--body-only' in sys.argv:
    sys.argv.remove('--body-only')
    code=code.replace("for state in ('clothed','bare'):","for state in ('bare',):")
    code=code.replace("states=['clothed','bare']","states=['bare']")
namespace = dict(__file__=str(source),__name__='r18_native_renderer')
exec(compile(code,str(source),'exec'),namespace)
namespace['main']()
