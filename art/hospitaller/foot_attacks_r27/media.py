"""Reuse the checked native RGB compositor, with explicit attack filenames."""
import sys
import json
from pathlib import Path

grid = '--grid' in sys.argv
if grid:
    sys.argv.remove('--grid')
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
if grid:
    changes.update({
        "w*len(report['views']),h+58": "w*3,h*2+90",
        '(column*w,58)': '((column%3)*w,58+(column//3)*(h+32))',
        '(column*w+12,34)': '((column%3)*w+12,34+(column//3)*(h+32))',
        'crop((view_at*w,58,(view_at+1)*w,h+58))':
            'crop(((view_at%3)*w,58+(view_at//3)*(h+32),(view_at%3+1)*w,58+(view_at//3)*(h+32)+h))',
    })
for before, after in changes.items():
    expected = 2 if before in ("sequences['clothed']", '(column*w,58)', '(column*w+12,34)') else 1
    assert code.count(before) == expected, before
    code = code.replace(before, after)
namespace = dict(__file__=str(source), __name__='r27_native_media')
exec(compile(code, str(source), 'exec'), namespace)
namespace['main']()
if grid:
    output = Path(sys.argv[sys.argv.index('--out') + 1]) / 'media.json'
    render = Path(sys.argv[sys.argv.index('--render') + 1]) / 'render.json'
    report = json.loads(output.read_text())
    source_report = json.loads(render.read_text())
    assert len(source_report['views']) == 6
    report['layout'] = dict(columns=3, rows=2, header=58, row_gap=32,
                            panel_width=source_report['dimensions'][0], panel_height=source_report['dimensions'][1])
    output.write_text(json.dumps(report, indent=2) + '\n')
