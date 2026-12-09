"""Small diagnostic builds with safe copied environments and no live writes."""
import argparse
import json
import os
from pathlib import Path
import subprocess
import hashlib
import winreg

O=Path(__file__).resolve().parent
R=O.parents[3]
parser=argparse.ArgumentParser()
parser.add_argument('name')
parser.add_argument('command',nargs=argparse.REMAINDER)
a=parser.parse_args()
assert a.name.replace('-','').replace('_','').isalnum()
command=a.command[1:] if a.command[:1]==['--'] else a.command
if command[:1]==['--command-file']:
    command=json.loads(Path(command[1]).read_bytes())
assert command
folder=O/'_work';folder.mkdir(exist_ok=True)
out=folder/(a.name+'.txt')
assert not out.exists(),'Preserve the previous diagnostic log'

def environment_snapshot():
    result={}
    for label,hive,key in [('user',winreg.HKEY_CURRENT_USER,'Environment'),
                           ('machine',winreg.HKEY_LOCAL_MACHINE,r'SYSTEM\CurrentControlSet\Control\Session Manager\Environment')]:
        rows=[]
        with winreg.OpenKey(hive,key) as opened:
            for index in range(winreg.QueryInfoKey(opened)[1]):
                rows.append(winreg.EnumValue(opened,index))
        rows.sort(key=lambda row:row[0].casefold())
        # Include registry value types and exact values in the comparison, but
        # store only the digest/count so private environment values never leak.
        encoded=json.dumps(rows,sort_keys=True,ensure_ascii=True,default=repr).encode()
        result[label]={'sha256':hashlib.sha256(encoded).hexdigest(),'values':len(rows)}
    return result
env=dict(os.environ,DOTNET_ADD_GLOBAL_TOOLS_TO_PATH='false',DOTNET_GENERATE_ASPNET_CERTIFICATE='false',
         DOTNET_CLI_TELEMETRY_OPTOUT='1',DOTNET_NOLOGO='1',PYTHONDONTWRITEBYTECODE='1',
         OMP_NUM_THREADS='1',OPENBLAS_NUM_THREADS='1',MKL_NUM_THREADS='1')
before=environment_snapshot()
try:
    with out.open('w',encoding='utf8') as log:
        result=subprocess.run(command,cwd=R,env=env,stdout=log,stderr=subprocess.STDOUT,
                              creationflags=0x08000000|0x00004000,timeout=180)
finally:
    after=environment_snapshot()
    out.with_suffix('.environment.json').write_text(json.dumps(
        {'before':before,'after':after,'unchanged':before==after},indent=2)+'\n',encoding='utf8')
assert before==after,'Persistent environment changed concurrently; inspect, do not overwrite it'
print(out.read_text(encoding='utf8',errors='replace')[-3500:])
raise SystemExit(result.returncode)
