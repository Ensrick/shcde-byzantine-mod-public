"""Same checked native RGB compositor, with explicit whole-arm review label."""
from pathlib import Path
source=Path(__file__).resolve().parent.parent/'overhead_cut_r36/media.py'
exec(compile(source.read_text(),str(source),'exec'),dict(__file__=str(source),__name__='__main__'))
