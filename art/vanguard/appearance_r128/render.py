"""Render every retained shield using the frozen R127 adapter and camera recipe."""
from pathlib import Path
import argparse,sys

ap=argparse.ArgumentParser();ap.add_argument('--out',required=True)
a=ap.parse_args(sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else [])
p=Path(__file__).resolve().parent.parent/'appearance_r127/render.py'
s=p.read_text()
edits={"O=Path('C:/CodexArtReviews/vanguard-r127')":"O=Path("+repr(Path(a.out).as_posix())+")",
       "for key in ['cross_bs_gold','four_discs_gold']:":"for key in [r['key'] for r in rows]:",
       "R127 CROSS REVIEW COMPLETE":"R128 ALL NINE SHIELDS REVIEW COMPLETE"}
for old,new in edits.items():
    assert s.count(old)==1,'R127 recipe changed: '+old
    s=s.replace(old,new)
exec(compile(s,str(p),'exec'),{'__file__':str(p),'__name__':'__main__'})
