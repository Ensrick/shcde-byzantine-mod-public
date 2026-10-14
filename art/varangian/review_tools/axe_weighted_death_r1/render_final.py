from pathlib import Path
exec(compile(Path(__file__).with_name('render.py').read_text(),str(Path(__file__).with_name('render.py')),'exec'))
