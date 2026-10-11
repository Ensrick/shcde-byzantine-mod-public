from pathlib import Path
O=Path(__file__).resolve().parent;R=O.parents[3]
source=R/'art/border_rider/review/flank_anchor_r151/choose.py'
exec(compile(source.read_text(),str(source),'exec'))
