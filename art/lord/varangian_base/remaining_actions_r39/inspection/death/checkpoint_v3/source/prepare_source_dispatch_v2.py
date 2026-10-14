from pathlib import Path
import ast,hashlib,json
own=Path(__file__).resolve().parent
s=(own/'dispatch_source_probe_job25.py').read_text(encoding='utf-8')
s=s.replace('SOURCE_FLOOR_PROBE_V1_FREEZE.json','SOURCE_FLOOR_PROBE_V2_FREEZE.json').replace('probe_accepted_floor_v1.py','probe_accepted_floor_v2.py')
s=s.replace("assert available()>=4*1024**3,('Root25 observer4GiB launch floor',available())","assert available()>=5*1024**3,('Original observer5GiB launch floor',available())")
s=s.replace('free<4*1024**3','free<6*1024**3').replace('launch_floor_bytes=4*1024**3','launch_floor_bytes=5*1024**3')
s=s.replace('startup_sustained_gate_seconds=15','startup_sustained_gate_seconds=15,startup_sustained_floor_bytes=6*1024**3')
s=s.replace('Root25 sustained startup gate','Root source observer sustained6GiB startup gate')
p=own/'dispatch_floor_probe_v2.py';ast.parse(s);p.write_text(s,encoding='utf-8')
def sha(p):
    with Path(p).open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
freeze=own/'SOURCE_FLOOR_PROBE_V2_FREEZE.json';f=json.loads(freeze.read_text(encoding='utf-8'));f['dependencies'][str(p)]=sha(p);f['resource']='Original5GiBlaunch floor plus6GiBsustained15-second warm gate/live2GiB/.5seconds/two threads/BelowNormal/owned300seconds; requires fresh exclusive rootgrant, never starts itself.'
freeze.write_text(json.dumps(f,indent=2)+'\n',encoding='utf-8')
print('V2_SOURCE_DISPATCH_READY',sha(freeze),sha(p))
