import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from worker import run
run((4,5,6,7),'results_second.json')
