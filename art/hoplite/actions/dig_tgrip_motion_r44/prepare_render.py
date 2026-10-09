import json,hashlib
from pathlib import Path
H=Path(__file__).resolve().parent;OLD=H.parent/'dig_dgrip_reset_r43'
source=OLD/'render_static_aj.py';data=source.read_text(encoding='utf-8')
# Same fixed anatomical view bank and production material recipe.
(H/'out/directions_aj.json').write_bytes((OLD/'out/directions_aj.json').read_bytes())
(H/'render_motion.py').write_text(data,encoding='utf-8')
check=json.loads((H/'out/level_start.json').read_bytes());check.update(passed=check['native_guard']['passed'],sha256=check['scene_sha256'])
(H/'out/level_start_checks.json').write_text(json.dumps(check,indent=2)+'\n',encoding='utf-8')
row={'fps':60,'duration':0,'knots':[{'t':0,'phase':'level initial stance'}],'static_validation_receipt':{'path':'art/hoplite/actions/dig_tgrip_motion_r44/out/level_start_checks.json','sha256':hashlib.sha256((H/'out/level_start_checks.json').read_bytes()).hexdigest()}}
(H/'static_cycle.json').write_text(json.dumps(row,indent=2)+'\n',encoding='utf-8')
