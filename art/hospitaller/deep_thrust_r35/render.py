"""Use the identical wide native-material camera as the rejected R34 preview."""
from pathlib import Path

source=Path(__file__).resolve().parent.parent/'body_thrust_r34/render.py'
exec(compile(source.read_text(),str(source),'exec'),dict(__file__=str(source),__name__='__main__'))
