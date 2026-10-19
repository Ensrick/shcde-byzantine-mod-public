"""Launch one owned hidden worker, refusing overlapping owned work."""
import json, os, subprocess, sys
from common import H, S, record
S.mkdir(parents=True, exist_ok=True)
script=H/(sys.argv[1]+'.py')
assert script.is_file()
query="Get-CimInstance Win32_Process -Filter \"Name='blender.exe'\" | Select-Object ProcessId,ParentProcessId,CommandLine | ConvertTo-Json -Compress"
raw=subprocess.check_output(['powershell.exe','-NoProfile','-NonInteractive','-Command',query],text=True).strip()
processes=json.loads(raw) if raw else []
if isinstance(processes,dict):processes=[processes]
active=[p for p in processes if str(H).lower() in (p.get('CommandLine') or '').lower()]
assert not active,active
out=S/(sys.argv[1]+'.log');err=S/(sys.argv[1]+'.stderr.log')
assert not out.exists() and not err.exists(),'Preserve previous logs before rerunning'
cmd=['C:/Program Files/Blender Foundation/Blender 4.4/blender.exe','--background','--factory-startup','--threads','4','--python-exit-code','1','--python',str(script),'--',*sys.argv[2:]]
with out.open('wb') as stdout,err.open('wb') as stderr:
    p=subprocess.Popen(cmd,stdout=stdout,stderr=stderr,creationflags=subprocess.CREATE_NO_WINDOW|subprocess.BELOW_NORMAL_PRIORITY_CLASS)
record('worker.json',dict(pid=p.pid,cmd=cmd,stage=sys.argv[1]))
print(json.dumps(dict(pid=p.pid,stage=sys.argv[1])),flush=True)
code=p.wait()
print('OWNED_WORKER_EXIT',code,flush=True)
sys.exit(code)
