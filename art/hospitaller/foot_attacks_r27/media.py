"""Reuse the checked native RGB compositor, with explicit attack filenames."""
import sys
from pathlib import Path

bare = '--bare-motion' in sys.argv
if bare:
    sys.argv.remove('--bare-motion')
source = Path(__file__).resolve().parent.parent / 'run_cloth_r26/media.py'
code = source.read_text()
changes = {"f'run_{state}.gif'": "f'overhead_{state}.gif'"}
if bare:
    changes.update({
        "panel('clothed',view,index)": "panel('bare',view,index)",
        "sequences['clothed']": "sequences['bare']",
        "if state=='clothed':": "if state=='bare':",
    })
for before, after in changes.items():
    expected = 2 if before == "sequences['clothed']" else 1
    assert code.count(before) == expected, before
    code = code.replace(before, after)
namespace = dict(__file__=str(source), __name__='r27_native_media')
exec(compile(code, str(source), 'exec'), namespace)
namespace['main']()
