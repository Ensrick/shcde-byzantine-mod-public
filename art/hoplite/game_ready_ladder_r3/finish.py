"""Use the unchanged release finisher with a private cache directory."""
from pathlib import Path
p=Path(__file__).resolve().parent.parent/'game_ready_r1/finish.py'
exec(compile(p.read_text(),str(p),'exec'),globals())
