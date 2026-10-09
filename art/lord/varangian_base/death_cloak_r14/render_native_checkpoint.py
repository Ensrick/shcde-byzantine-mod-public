"""Any retained raw review checkpoint, with matching original source body time."""
from pathlib import Path
import sys,hashlib
base=Path(__file__).with_name('render_clasp_checkpoint.py')
assert hashlib.sha256(base.read_bytes()).hexdigest()=='c6e84ef65d23272c403bd0e68c6960382586b4be24458a610fd32e326409773e'
checkpoint_frame=int(sys.argv[-3]);assert 120<=checkpoint_frame<=444
code=base.read_text()
for old,new in [('preview_120.json',f'preview_{checkpoint_frame:03d}.json'),('preview_120.npz',f'preview_{checkpoint_frame:03d}.npz'),
 ('for f in [start]:','for f in [checkpoint_frame]:'),('rendered_frames=[120]','rendered_frames=[checkpoint_frame]'),
 ('One early standing raw native snapshot only','One raw native phase snapshot only')]:
 assert code.count(old)==1,old;code=code.replace(old,new)
exec(compile(code,str(base),'exec'),globals())
