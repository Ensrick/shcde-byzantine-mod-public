from pathlib import Path
exec(compile(Path(__file__).with_name('shield.py').read_text(),str(Path(__file__).with_name('shield.py')),'exec'))
