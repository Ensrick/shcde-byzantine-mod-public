from pathlib import Path
exec(compile(Path(__file__).with_name('check.py').read_text(),str(Path(__file__).with_name('check.py')),'exec'))
