import sys
from pathlib import Path
sys.argv.extend(['--board','--hand-velocity'])
exec(compile(Path(__file__).with_name('axe_free.py').read_text(),str(Path(__file__).with_name('axe_free.py')),'exec'))
