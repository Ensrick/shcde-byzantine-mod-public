from pathlib import Path
import hashlib,json,ast
own=Path(__file__).resolve().parent
s=(own/'dispatch_floor_probe_v1.py').read_text(encoding='utf-8')
s=s.replace("assert available()>=5*1024**3,('Source observer conservative5GiB launch floor',available())", "assert available()>=4*1024**3,('Root25 observer4GiB launch floor',available())")
s=s.replace("assert available()>=5*1024**3,('Source observer conservative5GiB launch floor',available())", "assert available()>=4*1024**3,('Root25 observer4GiB launch floor',available())")
# Preserve the complete original frozen inputs; the distinct wrapper is sealed
# by a new job25 manifest and its own receipt hash.
s=s.replace("    freeze=OWN/'SOURCE_FLOOR_PROBE_V1_FREEZE.json'", "    gate_started=time.monotonic();stable_started=gate_started;startup=[]\n    while time.monotonic()-stable_started<15:\n        now=time.monotonic();free=available();startup.append(dict(seconds=now-gate_started,available=free))\n        if free<4*1024**3:stable_started=now\n        assert now-gate_started<60,'Root25 sustained startup gate not available within60seconds'\n        time.sleep(.5)\n    freeze=OWN/'SOURCE_FLOOR_PROBE_V1_FREEZE.json'")
s=s.replace("launch_floor_bytes=5*1024**3","launch_floor_bytes=4*1024**3").replace("max_seconds=600","max_seconds=300").replace("time.monotonic()-start>600","time.monotonic()-start>300").replace("Owned600-second bound","Owned300-second bound")
s=s.replace("dependencies=dependencies,freeze_sha256=sha(freeze)","startup_sustained_gate_seconds=15,startup_gate_samples=startup,dependencies=dependencies,freeze_sha256=sha(freeze)")
p=own/'dispatch_source_probe_job25.py';ast.parse(s);p.write_text(s,encoding='utf-8')
def sha(p):
    with Path(p).open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
manifest=dict(status='ROOT_SLOT25 exclusive source-floor observer grant',source_original_freeze=str(own/'SOURCE_FLOOR_PROBE_V1_FREEZE.json'),source_original_freeze_sha256=sha(own/'SOURCE_FLOOR_PROBE_V1_FREEZE.json'),runner=str(p),runner_sha256=sha(p),startup_floor_gib=4,startup_sustained_seconds=15,live_reserve_gib=2,monitor_seconds=.5,threads=2,priority='BelowNormal',owned_max_seconds=300,clock_check=True,scope='Original R9 source actual floor/rawmace/11phases + temporary exactsourceaction time/key/handle x2/649curve evaluations only; no currentmodeljob, geometry edits or native source save.')
(own/'SOURCE_PROBE_JOB25_GRANT.json').write_text(json.dumps(manifest,indent=2)+'\n',encoding='utf-8')
print(sha(p))
