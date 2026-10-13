"""Run exact chart, source-motion, raw-playback and actual equipped checks."""
from pathlib import Path

HERE = Path(__file__).resolve().parent
implementation = HERE / 'check.py'
code = implementation.read_text()
marker = "(HERE / 'settings.py',"
assert code.count(marker) == 1
code = code.replace(marker, "(HERE / 'clean_settings.py',")
marker = 'completed = []'
assert code.count(marker) == 1
code = code.replace(marker, "steps.append((HERE / 'input_capture.py', ['--source', str(source), '--out', str(out / 'capture_inputs.json')]))\ncompleted = []")
exec(compile(code, str(implementation), 'exec'), dict(__file__=str(implementation), __name__='r25_clean_checks'))
