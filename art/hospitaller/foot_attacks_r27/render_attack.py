"""Native-material six-view review of the exact frozen attack, garments ON/OFF."""
from pathlib import Path

source = Path(__file__).resolve().parent.parent / 'sword_inspection_idle_r12/render_idle.py'
code = source.read_text()
changes = {
    'preferences.refresh_devices()': "preferences.get_devices_for_type('OPTIX')",
    'duration=8,': "duration=(r['end']-r['start'])/r['fps'],",
}
for before, after in changes.items():
    assert code.count(before) == 1
    code = code.replace(before, after)
namespace = dict(__file__=str(source), __name__='r27_frozen_native_review')
exec(compile(code, str(source), 'exec'), namespace)
namespace['main']()
