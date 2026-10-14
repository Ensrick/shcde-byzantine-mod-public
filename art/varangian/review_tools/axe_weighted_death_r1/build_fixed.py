from pathlib import Path
exec(compile(Path(__file__).with_name('build.py').read_text(),str(Path(__file__).with_name('build.py')),'exec'))
