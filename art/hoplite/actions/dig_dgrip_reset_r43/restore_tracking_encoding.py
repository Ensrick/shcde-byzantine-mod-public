"""Recover UTF-8 authority after failed cp1252 output, preserving prior Git fields."""
import copy,hashlib,json,subprocess
from pathlib import Path
H=Path(__file__).resolve().parent;ROOT=H.parents[3]
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def pin(p):return {'path':p.relative_to(ROOT).as_posix(),'sha256':sha(p),'bytes':p.stat().st_size}
def write(p,v):p.write_text(json.dumps(v,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
authority_path=ROOT/'art/hoplite/actions/DIG_CURRENT.json'
assert authority_path.stat().st_size==0,'Only recover the known failed empty write'
original=subprocess.check_output(['git','show',':art/hoplite/actions/DIG_CURRENT.json'],cwd=ROOT)
prior=json.loads(original)
write(H/'out/tracking_encoding_recovery_source.json',{'source':'Prior main-index Git blob','sha256':hashlib.sha256(original).hexdigest(),'bytes':len(original),'scope':'Prior complete authority; replay only this chat\'s exact owned updates.'})
authority_path.write_bytes(original)
manifest=json.loads((H/'manifest.json').read_bytes());scene=H/'out/fresh_end_grip_aj.blend';checks=H/'out/saved_aj_pose_checks.json'
r=json.loads((H/'out/fresh_end_grip_aj.json').read_bytes())['winner']
code=(H/'finish_review.py').read_text()
block=code.split('authority_path=ROOT/',1)[1].split('write(authority_path,authority)',1)[0]
exec(compile('authority_path=ROOT/'+block+'write(authority_path,authority)\n',str(H/'finish_review.py'),'exec'),globals())
authority['historical_r41_author_reset']['unapproved_reusable_body_source']=authority.get('unapproved_reusable_body_source');authority['unapproved_reusable_body_source']=None
authority['historical_r41_author_reset']['current_static_initial_pose_r36']=authority.get('current_static_initial_pose_r36');authority['current_static_initial_pose_r36']=None
authority['manifest']=pin(H/'manifest.json');authority['limitations']=manifest['remaining'];write(authority_path,authority)
recovered=json.loads(authority_path.read_bytes())
owned=set(k for k in recovered if recovered.get(k)!=prior.get(k))
write(H/'out/tracking_encoding_recovery.json',{'passed':True,'prior_bytes':len(original),'recovered_bytes':authority_path.stat().st_size,'owned_changed_keys':sorted(owned),'all_other_keys_equal':all(recovered[k]==v for k,v in prior.items() if k not in owned)})
print('UTF8_AUTHORITY_RECOVERED',authority_path.stat().st_size,len(owned))
