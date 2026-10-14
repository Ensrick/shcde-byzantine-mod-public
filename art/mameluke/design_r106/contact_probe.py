from pathlib import Path
import sys,json,importlib.util
H=Path(__file__).resolve().parent;sys.path.insert(0,str(H));import pose as p
spec=importlib.util.spec_from_file_location('r106_contacts',H/'contacts.py');c=importlib.util.module_from_spec(spec);spec.loader.exec_module(c)
x=p.open_source();v=json.loads((H/'arm_fit.json').read_text(encoding='utf-8'))['native_guarded_arm'];scope=c.install_cuff_scope();rows=[]
for t in [0,.9,1.7,2.8,3.6,4.8,6.2,7.2]:
 p.edit(x,1+(t%3.6)*40,t,v);rows.append({'seconds':t,'saber':c.saber_contacts(x),'cuff':c.cuff_contacts(scope)})
 print('## measured contacts',json.dumps(rows[-1]),flush=True)
c.remove_cuff_scope(scope);out=H/'contact_probe_e.json';assert not out.exists();out.write_text(json.dumps(rows,indent=2),encoding='utf-8')
