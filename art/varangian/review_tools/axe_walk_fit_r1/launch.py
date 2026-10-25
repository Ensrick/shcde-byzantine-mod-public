"""Launch only this batch, with a copied child environment and fresh logs."""
import json,os,subprocess,sys
from common import *
S.mkdir(parents=True,exist_ok=True);stage=sys.argv[1];script=H/(stage+'.py');assert script.is_file()
query="Get-CimInstance Win32_Process -Filter \"Name='blender.exe'\" | Select-Object ProcessId,CommandLine | ConvertTo-Json -Compress"
raw=subprocess.check_output(['powershell.exe','-NoProfile','-NonInteractive','-Command',query],text=True).strip()
rows=json.loads(raw) if raw else []
if isinstance(rows,dict):rows=[rows]
assert not [p for p in rows if str(H).lower() in (p.get('CommandLine') or '').lower()],rows
out=S/(stage+'.log');err=S/(stage+'.stderr.log');assert not out.exists() and not err.exists(),'Preserve prior output before replay'
temp=S/'tmp';temp.mkdir(exist_ok=True);env=os.environ.copy();env.update(TEMP=str(temp),TMP=str(temp),PYTHONDONTWRITEBYTECODE='1')
cmd=['C:/Program Files/Blender Foundation/Blender 4.4/blender.exe','--background','--factory-startup','--threads','4','--python-exit-code','1','--python',str(script),'--',*sys.argv[2:]]
with out.open('wb') as stdout,err.open('wb') as stderr:
    child=subprocess.Popen(cmd,stdout=stdout,stderr=stderr,env=env,creationflags=subprocess.CREATE_NO_WINDOW|subprocess.BELOW_NORMAL_PRIORITY_CLASS)
    record('worker.json',dict(pid=child.pid,stage=stage,command=cmd));print('AXE_WALK_STAGE',stage,child.pid,flush=True);code=child.wait()
print('AXE_WALK_EXIT',stage,code,flush=True);sys.exit(code)
