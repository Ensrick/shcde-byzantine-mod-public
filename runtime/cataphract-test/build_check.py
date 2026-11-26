"""Bounded build/check child environment; no persistent tool/PATH/config writes."""
from pathlib import Path
import argparse,hashlib,json,os,subprocess,sys,time,winreg
p=argparse.ArgumentParser();p.add_argument('--attempt',type=int,default=1);p.add_argument('--phase',choices=['all','lifecycle'],default='all');p.add_argument('--source-ref');args=p.parse_args()
H=Path(__file__).resolve().parent;R=H.parents[1];W=R/'_work/cataphract-first-test-20261022'/('build' if args.attempt==1 else f'build{args.attempt}');W.mkdir(parents=True,exist_ok=True)
env=dict(os.environ,DOTNET_ADD_GLOBAL_TOOLS_TO_PATH='false',DOTNET_GENERATE_ASPNET_CERTIFICATE='false',DOTNET_CLI_TELEMETRY_OPTOUT='1',MSBUILDDISABLENODEREUSE='1')
def registry():
    rows=[]
    for hive,path in [(winreg.HKEY_CURRENT_USER,'Environment'),(winreg.HKEY_LOCAL_MACHINE,r'SYSTEM\CurrentControlSet\Control\Session Manager\Environment')]:
        with winreg.OpenKey(hive,path) as key:
            for name in ['Path','DOTNET_ADD_GLOBAL_TOOLS_TO_PATH','DOTNET_GENERATE_ASPNET_CERTIFICATE']:
                try:value,kind=winreg.QueryValueEx(key,name);rows.append([hive,name,kind,hashlib.sha256(str(value).encode()).hexdigest()])
                except FileNotFoundError:rows.append([hive,name,None,None])
    return rows
before=registry()
commands=[] if args.phase=='lifecycle' else [['dotnet','build',str(H/'CataphractTest.csproj'),'-c','Release','--nologo','/m:1','/nodeReuse:false'],['dotnet','build',str(H/'checks/Checks.csproj'),'-c','Release','--nologo','/m:1','/nodeReuse:false'],['dotnet',str(H/'checks/bin/Release/net9.0/Checks.dll')]]
commands+=[['dotnet','build',str(H/'checks/Lifecycle.csproj'),'-c','Release','--nologo','/m:1','/nodeReuse:false']]
commands+=[['dotnet',str(H/'checks/bin/Release/net9.0/Lifecycle.dll'),mode,str(W/('fixture_'+mode))] for mode in ['normal','delay','hash','missing','bound','observe']]
if args.source_ref:
    assert len(args.source_ref)==40 and all(c in '0123456789abcdef' for c in args.source_ref)
    for command in commands:
        if len(command)>1 and command[1]=='build':command+=['-p:SourceRevisionId='+args.source_ref,'-p:ContinuousIntegrationBuild=true']
results=[]
for i,command in enumerate(commands):
    out=W/f'step{i}.log';assert not out.exists(),'Preserve prior build evidence before a new attempt'
    t=time.monotonic();p=subprocess.run(command,cwd=R,env=env,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,timeout=180,creationflags=subprocess.CREATE_NO_WINDOW);out.write_bytes(p.stdout)
    results.append({'command':command,'exit_code':p.returncode,'seconds':time.monotonic()-t});(W/'result.json').write_text(json.dumps(results,indent=2)+'\n',encoding='utf8')
    print(p.stdout.decode('utf8',errors='replace')[-3500:],flush=True)
    after=registry();(W/'persistent_environment.json').write_text(json.dumps({'before':before,'after':after,'unchanged':before==after,'safe_child_dotnet_defaults':True},indent=2)+'\n',encoding='utf8');assert before==after,'Persistent environment changed; investigate, do not restore an old PATH'
    if p.returncode:sys.exit(p.returncode)
