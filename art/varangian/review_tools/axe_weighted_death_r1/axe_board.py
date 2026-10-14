import sys
from pathlib import Path
sys.argv.append('--board')
exec(compile(Path(__file__).with_name('axe_free.py').read_text(),str(Path(__file__).with_name('axe_free.py')),'exec'))
