import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from renderer import run
run((1,2,3))
