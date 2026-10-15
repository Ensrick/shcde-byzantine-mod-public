from pathlib import Path
path = Path(__file__).with_name('check.py')
exec(compile(path.read_text(), str(path), 'exec'))
