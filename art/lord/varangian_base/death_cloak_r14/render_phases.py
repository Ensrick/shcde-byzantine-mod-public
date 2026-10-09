"""Five diagnostic death phases, clearly separate from the complete motion review."""
import json,hashlib
from pathlib import Path
base=Path(__file__).with_name('render_action.py')
assert hashlib.sha256(base.read_bytes()).hexdigest()=='abb634c9175e94ccc1814cf38e631f854047d9318bde9faa7426a581fe027e2a'
code=base.read_text()
for old,new in [('for f in range(start,end+1):','for f in [start,start+40,start+80,start+160,end]:'),
 ('(240,320)','(480,640)'),('resolution=[240,320]','resolution=[480,640]'),
 ('Complete death, actual','Five diagnostic death poses, actual'),('Death Cycles complete','Death phases complete')]:
 assert code.count(old)==1;code=code.replace(old,new)
exec(compile(code,str(base),'exec'),globals())
r=json.loads((out/'receipt.json').read_text());r['rendered_frames']=[start,start+40,start+80,start+160,end]
(out/'receipt.json').write_text(json.dumps(r,indent=2))
