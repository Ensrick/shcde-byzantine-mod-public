"""Pinned production packing, with a separate triangular overlay namespace."""
import hashlib
from pathlib import Path
H=Path(__file__).resolve().parent;R=H.parents[2]
provider=H.parent/'game_ready_r135/pack.py'
assert hashlib.sha256(provider.read_bytes()).hexdigest()=='245aa4c7644b708d7807952e83d212aebda92af3f18c0025881bc678b81e9003'
text=provider.read_text()
changes=[
 ("base=O/'baseline/Vanguard/body_skirmisher'","base=Path(plan['retained_r135_output'])/'baseline/Vanguard/body_skirmisher'"),
 ("out=O/'package/units/Vanguard/shields'/key/'body_skirmisher'","out=O/'package/units/Vanguard/shields/triangular'/key/'body_skirmisher'"),
 ("d=O/'frames'/key/group['name'];record=read(d/'frames.json')","d=Path(plan['triangle_output'])/'frames'/key/group['name'];record=read(d/'frames.json');assert record['source']==group and record['shield_shape']=='triangular'"),
 ("if key=='chevrons_white':","if False: # Default full bank and icons belong to the original shape"),
 ("(O/'pack_audit.json')","(O/'triangle_pack_audit.json')")]
for old,new in changes:
 assert text.count(old)==(2 if old=="if key=='chevrons_white':" else 1),('Provider changed',old)
 text=text.replace(old,new)
exec(compile(text,str(provider),'exec'),globals())
