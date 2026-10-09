"""Two corrected borders, all other pattern behavior inherited unchanged."""
from pathlib import Path
import sys,argparse
H=Path(__file__).resolve().parent;sys.path.insert(0,str(H))
ap=argparse.ArgumentParser();ap.add_argument('--out',required=True);a=ap.parse_args(sys.argv[sys.argv.index('--')+1:])
p=H.parent/'appearance_r127/render.py';s=p.read_text()
edits={"O=Path('C:/CodexArtReviews/vanguard-r127')":"O=Path("+repr(Path(a.out).as_posix())+")",
 'import adapter,gear_kit':'import pattern_adapter as adapter,gear_kit',
 "for key in ['cross_bs_gold','four_discs_gold']:":"for key in ['flower_border','crescent_star']:",
 'R127 CROSS REVIEW COMPLETE':'R132 TWO BORDER REVIEW COMPLETE'}
for old,new in edits.items():assert s.count(old)==1,old;s=s.replace(old,new)
exec(compile(s,str(p),'exec'),{'__file__':str(p),'__name__':'__main__'})
