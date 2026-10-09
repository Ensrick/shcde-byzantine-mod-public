"""Same strict seam gates over the complete death, including quarter-source times."""
import bpy,json,hashlib
from pathlib import Path
base=Path(__file__).parent.parent/'seam_repair_r11/audit_join_strict.py'
assert hashlib.sha256(base.read_bytes()).hexdigest()=='3ad63e9a0436fa3c8600e2cb00f987a5df09d2e511be92d3c393c4a07e43ddc6'
r=json.loads((Path(bpy.data.filepath).parent/'report.json').read_text())
lo,hi=r['review_frames'];N=(hi-lo)*2+1
assert r['displayed_mantle'] in ['R2 physical cloak | Shoulder wrap','Broad shoulder drape and clasp fronts']
phases=sorted(set(round((N-1)*v) for v in [0,.2,.5,.8,1]))
code=base.read_text()
assert code.count('Broad shoulder drape and clasp fronts')==2
code=code.replace('Broad shoulder drape and clasp fronts',r['displayed_mantle'])
for old,new in [('range(361)','range(N)'),('step in [0,88,118,200,360]','step in phases'),('samples=361','samples=N')]:
 assert code.count(old)==1;code=code.replace(old,new)
exec(compile(code,str(base),'exec'),globals())
