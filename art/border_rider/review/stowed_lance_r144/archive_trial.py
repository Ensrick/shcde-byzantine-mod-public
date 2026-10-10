"""Preserve rejected geometry trial, logs and original recipe before revision."""
import shutil,json,hashlib
from pathlib import Path
O=Path(__file__).resolve().parent;R=O.parents[3];D=O/'rejected_fit_v2';D.mkdir(exist_ok=False)
files=[O/'fit_carry.py',*[O/(f'standing_aim_{i}_receipt.json') for i in range(3)]]
files += [R/f'art/varangian/_scratch/logs/{tag}{suffix}' for tag in ('br_r144_inventory','br_r144_inventory_v2','br_r144_fit','br_r144_fit_v2') for suffix in ('.log','.err')]
records=[]
for p in files:
 if not p.exists():continue
 dest=D/p.name;shutil.copyfile(p,dest)
 records.append({'source':p.relative_to(R).as_posix(),'preserved':dest.relative_to(O).as_posix(),'sha256':hashlib.sha256(dest.read_bytes()).hexdigest()})
(D/'failure.json').write_text(json.dumps({'status':'rejected','failure':'First saddle carry cleared horse but intersects rider arm during standing_aim_3; candidate is not approved, exported or installed. Inventory name and import errors are also preserved.','files':records,'installed':False},indent=2)+'\n',encoding='utf-8',newline='\n')
print('Preserved',len(records),'rejected trial files')
