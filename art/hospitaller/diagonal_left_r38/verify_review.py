"""Same complete alpha framing, native mask and GIF/sheet readback as R37."""
from pathlib import Path
source=Path(__file__).resolve().parent.parent/'whole_arm_overhead_r37/verify_review.py'
exec(compile(source.read_text(),str(source),'exec'),dict(__file__=str(source),__name__='__main__'))
