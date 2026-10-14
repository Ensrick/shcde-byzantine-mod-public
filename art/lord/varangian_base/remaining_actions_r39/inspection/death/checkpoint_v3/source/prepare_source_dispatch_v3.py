"""Fresh dispatch-order fix; source probe and all old frozen evidence retained."""
from pathlib import Path
import ast,json,hashlib
own=Path(__file__).resolve().parent
s=(own/'dispatch_floor_probe_v2.py').read_text(encoding='utf-8')
begin=s.index('    gate_started=time.monotonic()')
end=s.index("    freeze=OWN/'SOURCE_FLOOR_PROBE_V2_FREEZE.json'",begin)
gate=s[begin:end];s=s[:begin]+s[end:]
s=s.replace('SOURCE_FLOOR_PROBE_V2_FREEZE.json','SOURCE_FLOOR_PROBE_V3_FREEZE.json')
before="    for p,h in dependencies.items():assert sha(p)==h,('Frozen input drift',p)\n"
assert before in s
s=s.replace(before,before+gate)
s=s.replace("        child=subprocess.Popen(command,", "        launch_sample=available();assert launch_sample>=6*1024**3,('Fresh actual launch RAM below sustained6GiB policy',launch_sample)\n        state['actual_pre_popen_available_bytes']=launch_sample\n        child=subprocess.Popen(command,")
p=own/'dispatch_floor_probe_v3.py';ast.parse(s);p.write_text(s,encoding='utf-8')
def sha(p):
    with Path(p).open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
old=json.loads((own/'SOURCE_FLOOR_PROBE_V2_FREEZE.json').read_text(encoding='utf-8'))
old['dependencies']={k:v for k,v in old['dependencies'].items() if not k.endswith('dispatch_floor_probe_v2.py')}
old['dependencies'][str(p)]=sha(p)
old['status']='Fresh unrun V3 dispatcher: frozen input verification precedes sustained RAM gate and immediate actual-Popen RAM assertion; original source observer V2 unchanged'
f=own/'SOURCE_FLOOR_PROBE_V3_FREEZE.json';f.write_text(json.dumps(old,indent=2)+'\n',encoding='utf-8')
print('SOURCE_DISPATCH_V3_READY',sha(f),sha(p))
