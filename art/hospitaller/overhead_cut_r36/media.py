"""Native game-RGB six-view animation, no painted pose corrections."""
from pathlib import Path
source=Path(__file__).resolve().parent.parent/'foot_attacks_r27/media.py'
exec(compile(source.read_text(),str(source),'exec'),dict(__file__=str(source),__name__='__main__'))
