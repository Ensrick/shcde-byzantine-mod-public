"""Same actual thick-shell contact gate for the enlarged curved connector."""
import bpy,json,hashlib
from pathlib import Path
base=Path(__file__).parent.parent/'seam_repair_r11/audit_thick_bridge.py'
assert hashlib.sha256(base.read_bytes()).hexdigest()=='6a10fc1a424c83d4dd2c8b653d4e988a35e86f76d400e5c129eaaf58b3c79858'
code=base.read_text();r=json.loads((Path(bpy.data.filepath).parent/'report.json').read_text())
assert r['connector']['faces']==131
assert code.count('Broad shoulder drape and clasp fronts')==1
code=code.replace('Broad shoulder drape and clasp fronts',r['displayed_mantle'])
assert code.count('assert len(tri)==130')==1
code=code.replace('assert len(tri)==130',"assert len(tri)==2*len(data['bridge'])")
exec(compile(code,str(base),'exec'),globals())
