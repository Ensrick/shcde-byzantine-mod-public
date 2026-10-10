"""Pinned original controller with explicit module discovery and optional Ground."""
import sys
from pathlib import Path
H=Path(__file__).resolve().parent
sys.path[:0]=[str(H.parent/'game_ready_r137'),str(H.parent/'game_ready_r135')]
import resume_dig as original
text=original.adapted()
old="str(R/'art/vanguard/game_ready_r137/render_dig.py')"
assert text.count(old)==1
text=text.replace(old,"str(R/'art/vanguard/game_ready_r138/render_dig_optional.py')")
exec(compile(text,str(H.parent/'game_ready_r135/resume_pattern_banks.py'),'exec'),globals())
