"""Use the unchanged finishing path on the explicitly partial standing pilot."""
import sys,json,hashlib
from pathlib import Path
O=Path(__file__).resolve().parent;p=O/'finish.py';code=p.read_text();needle="('smoke' if args.smoke else 'raw')";assert code.count(needle)==1;code=code.replace(needle,"'standing_pilot'")
sys.argv=['finish.py','standing_aim_3'];exec(compile(code,str(p),'exec'),{'__file__':str(p)})
report=O/'_work/finished/standing_aim_3/frames.json';m=json.loads(report.read_bytes());assert not m['complete'];m.update(finish_wrapper_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),finish_injected_recipe_sha256=hashlib.sha256(code.encode()).hexdigest());report.write_text(json.dumps(m,indent=2)+'\n',encoding='utf8')
