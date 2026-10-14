from pathlib import Path
import sys,json
sys.path.insert(0,str(Path(__file__).resolve().parent))
from preview import run
run('loops_gpu',resume=True)
