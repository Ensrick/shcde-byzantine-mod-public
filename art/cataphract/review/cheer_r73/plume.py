"""Fresh helmet-driven chain physics on this cheer's exact captured colliders."""
from pathlib import Path
H=Path(__file__).resolve().parent;R=H.parents[3]
source=R/'art/cataphract/review/mace_swing_r55/plume_chain.py'
exec(compile(source.read_text(encoding='utf-8'),str(source),'exec'),{'__file__':str(source),'__name__':'__main__'})
