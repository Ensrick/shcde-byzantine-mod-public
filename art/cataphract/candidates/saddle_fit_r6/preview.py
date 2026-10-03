import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
import render
render.draw('draft_horse_side',1)
render.draw('draft_full_threequarter',2,horse_only=False)
