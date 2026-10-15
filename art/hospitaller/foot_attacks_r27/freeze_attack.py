"""Use the strict C0/M0/C1 freezer on this attack's own passed native samples."""
from pathlib import Path

source = Path(__file__).resolve().parent.parent / 'run_cloth_r26/dense_freeze.py'
code = source.read_text()
changes = {
    'preview_start=121,preview_end=241,': 'preview_start=121,preview_end=201,',
    'Original R23 actor clock, actual native60fps samples every original half-frame.':
        'Original R27 attack actor clock, actual native60fps samples every original half-frame.',
}
for before, after in changes.items():
    assert code.count(before) == 1
    code = code.replace(before, after)
namespace = dict(__file__=str(source), __name__='r27_exact_native_freeze')
exec(compile(code, str(source), 'exec'), namespace)
namespace['main']()
