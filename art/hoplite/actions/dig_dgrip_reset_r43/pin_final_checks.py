import hashlib,json
from pathlib import Path
H=Path(__file__).resolve().parent;ROOT=H.parents[3]
def pin(p):return {'path':p.relative_to(ROOT).as_posix(),'sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'bytes':p.stat().st_size}
p=H/'manifest.json';m=json.loads(p.read_bytes())
for key,name in [('direction_refusal_check','wrist_direction_refusal.json'),('standalone_recipe_check','recipe_reproduction_check.json')]:
    c=H/'out'/name;assert json.loads(c.read_bytes())['passed'];m[key]=pin(c)
m['remaining'].append('Joint verification is scoped to the original arm policy, declared soles and forward soft knees; hip/ankle clinical ranges and exact 3D reconstruction are not certified.')
p.write_text(json.dumps(m,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
a=ROOT/'art/hoplite/actions/DIG_CURRENT.json';d=json.loads(a.read_bytes());d['manifest']=pin(p);d['limitations']=m['remaining'];a.write_text(json.dumps(d,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print('Final verification receipts pinned.')
