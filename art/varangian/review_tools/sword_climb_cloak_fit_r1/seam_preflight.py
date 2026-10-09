"""Targeted native regression on every changed seam frame, before long review."""
import sys,json
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from common import *
frames=list(range(7))+list(range(138,145))
path=H/'cloth_checks.py';digest=sha(path);source=path.read_text()
assert source.count("range(r['frames'][1]+1)")==1
source=source.replace("range(r['frames'][1]+1)",repr(frames)).replace("record('cloth_checks.json'","record('seam_preflight.json'").replace("frames=r['frames']","frames="+repr(frames)).replace('Every integer native frame','Only the14 changed seam frames, not full native-action coverage')
exec(compile(source,str(path),'exec'),globals())
assert sha(path)==digest
r=json.loads((OUT/'seam_preflight.json').read_text());r['checked_helper_sha256']=digest;record('seam_preflight.json',r)
assert not r['issues'],r['issues']
