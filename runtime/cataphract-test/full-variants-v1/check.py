"""Compile the real candidate state; no game, source export or installed write."""
from pathlib import Path
import argparse, hashlib, json, os, subprocess, time, winreg
H=Path(__file__).resolve().parent;R=H.parents[2]
p=argparse.ArgumentParser();p.add_argument('--attempt',type=int,required=True);a=p.parse_args()
W=R/'_work/cataphract-full-variants-20261028'/f'state_checks_{a.attempt}'
W.mkdir(parents=True,exist_ok=False)
def registry():
    out=[]
    for hive,path in [(winreg.HKEY_CURRENT_USER,'Environment'),(winreg.HKEY_LOCAL_MACHINE,r'SYSTEM\CurrentControlSet\Control\Session Manager\Environment')]:
        with winreg.OpenKey(hive,path) as k:
            for name in ['Path','DOTNET_ADD_GLOBAL_TOOLS_TO_PATH','DOTNET_GENERATE_ASPNET_CERTIFICATE']:
                try:v,t=winreg.QueryValueEx(k,name);out.append([str(hive),name,t,hashlib.sha256(str(v).encode()).hexdigest()])
                except FileNotFoundError:out.append([str(hive),name,None,None])
    return out
env=dict(os.environ,DOTNET_ADD_GLOBAL_TOOLS_TO_PATH='false',DOTNET_GENERATE_ASPNET_CERTIFICATE='false',DOTNET_CLI_TELEMETRY_OPTOUT='1',MSBUILDDISABLENODEREUSE='1')
before=registry();results=[]
try:
    for i,command in enumerate([['dotnet','build',str(H/'Checks.csproj'),'-c','Release','--nologo','/m:1','/nodeReuse:false'],['dotnet',str(H/'bin/Release/net9.0/Checks.dll')]]):
        start=time.monotonic();c=subprocess.run(command,cwd=R,env=env,capture_output=True,timeout=180,creationflags=subprocess.CREATE_NO_WINDOW)
        (W/f'step{i}.log').write_bytes(c.stdout+c.stderr);results.append({'command':command,'exit':c.returncode,'seconds':time.monotonic()-start})
        print((c.stdout+c.stderr).decode(errors='replace')[-2200:],flush=True)
        if c.returncode:raise SystemExit(c.returncode)
finally:
    after=registry();(W/'result.json').write_text(json.dumps({'steps':results,'persistent_environment_unchanged':before==after,'safe_dotnet_child_defaults':True,'source_sha256':{f.name:hashlib.sha256(f.read_bytes()).hexdigest() for f in H.glob('*.cs')}},indent=2)+'\n')
    assert before==after,'Persistent environment changed; investigate without restoring a stale PATH'
