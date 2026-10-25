import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from current import execute
execute('prepare_media','e')
