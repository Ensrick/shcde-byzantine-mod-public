"""Same native lighting and six fixed cameras as R36."""
from pathlib import Path
source=Path(__file__).resolve().parent.parent/'overhead_cut_r36/render.py'
exec(compile(source.read_text(),str(source),'exec'),dict(__file__=str(source),__name__='__main__'))
