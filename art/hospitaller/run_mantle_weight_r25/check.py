"""Sequential source-preview checks; untouched native-input debt stays explicit."""
import json
import runpy
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
source = Path(sys.argv[sys.argv.index('--source') + 1])
out = Path(sys.argv[sys.argv.index('--out') + 1])
out.mkdir(parents=True, exist_ok=False)
steps = [
    (HERE / 'settings.py', ['--source', str(source), '--out', str(out / 'settings.json')]),
    (HERE.parent / 'run_mantle_r24/native_sample_audit.py', ['--source', str(source), '--out', str(out / 'native_samples.json')]),
    (HERE / 'shape_review.py', ['--source', str(source), '--out', str(out / 'shape.json')]),
    (HERE.parent / 'run_mantle_r24/audit.py', ['--source', str(source)]),
    (HERE.parent / 'run_mantle_r24/diagnose.py', ['--source', str(source), '--out', str(out / 'contacts.json'),
        '--step', '.5', '--mantle', 'R23 | frozen native mantle', '--native', 'R23 | native mantle']),
    (HERE.parent / 'run_mantle_r24/input_gap.py', ['--source', str(source), '--out', str(out / 'shield_parity.json'), '--step', '.5']),
]
completed = []
for script, arguments in steps:
    sys.argv = [str(script), '--', *arguments]
    print('R25 CHECK START', script.name, flush=True)
    runpy.run_path(str(script), run_name='__main__')
    completed.append(script.name)
    (out / 'progress.json').write_text(json.dumps(dict(completed=completed), indent=2) + '\n')
print('R25 SCOPED CHECKS COMPLETE; visual fit and inherited input gates are NOT accepted', flush=True)
