from pathlib import Path
path = Path(__file__).with_name('build.py')
exec(compile(path.read_text(), str(path), 'exec'))
