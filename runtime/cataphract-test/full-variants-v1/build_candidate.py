"""Committed-source candidate checks; safe child settings, no installation."""
from pathlib import Path
import argparse,hashlib,json,os,subprocess,sys,time,winreg
from xml.etree import ElementTree
H=Path(__file__).resolve().parent;R=H.parents[2];GAME=Path('C:/Program Files (x86)/Steam/steamapps/common/Stronghold Crusader Definitive Edition')
p=argparse.ArgumentParser();p.add_argument('--attempt',type=int,required=True);p.add_argument('--ref',required=True);a=p.parse_args()
W=R/'_work/cataphract-full-variants-20261028'/f'runtime_checks_{a.attempt}';W.mkdir(exist_ok=False)
env=dict(os.environ,DOTNET_ADD_GLOBAL_TOOLS_TO_PATH='false',DOTNET_GENERATE_ASPNET_CERTIFICATE='false',MSBUILDDISABLENODEREUSE='1',DOTNET_CLI_TELEMETRY_OPTOUT='1')
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def persistent():
    rows=[]
    for hive,path in [(winreg.HKEY_CURRENT_USER,'Environment'),(winreg.HKEY_LOCAL_MACHINE,r'SYSTEM\CurrentControlSet\Control\Session Manager\Environment')]:
        with winreg.OpenKey(hive,path) as key:
            for name in ['Path','DOTNET_ADD_GLOBAL_TOOLS_TO_PATH','DOTNET_GENERATE_ASPNET_CERTIFICATE']:
                try:value,kind=winreg.QueryValueEx(key,name);rows.append([str(hive),name,kind,hashlib.sha256(str(value).encode()).hexdigest()])
                except FileNotFoundError:rows.append([str(hive),name,None,None])
    return rows
def pins():return {p.relative_to(GAME).as_posix():sha(p) for parent in ['BepInEx/core','BepInEx/plugins','BepInEx/patchers','Stronghold Crusader Definitive Edition_Data/Managed'] for p in sorted((GAME/parent).rglob('*.dll'))}
ref=subprocess.check_output(['git','-C',str(R),'rev-parse',a.ref+'^{commit}']).decode().strip()
export=W/'source';export.mkdir();exported={}

def committed_blob(name):
    frozen=subprocess.check_output(['git','-C',str(R),'show',ref+':'+name])
    assert (R/name).read_bytes().replace(b'\r\n',b'\n')==frozen,('Uncommitted input',name)
    return frozen

projects = ('Variants', 'Checks', 'VariantContract')
local_names = subprocess.check_output(['git','-C',str(R),'ls-tree','-r','--name-only',ref,
    '--',H.relative_to(R).as_posix()]).decode().splitlines()
inputs = set(local_names)
for project in projects:
    path = H / (project + '.csproj')
    tree = ElementTree.fromstring(committed_blob(path.relative_to(R).as_posix()))
    for compile_item in tree.iter('Compile'):
        include = compile_item.attrib['Include'].replace('\\', '/')
        relative = (H / include).resolve().relative_to(R)
        if relative.suffix != '.cs' or any(token in include for token in ('$', '*', '?', ';', '%')):
            raise ValueError('Expected a single explicit repository C# source: ' + include)
        inputs.add(relative.as_posix())
for name in sorted(inputs):
    frozen = committed_blob(name)
    destination = export / name
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_bytes(frozen)
    exported[name] = sha(destination)
binary_home=export/H.relative_to(R)
before=persistent();dependencies=pins();steps=[]
commands=[['pwsh','-NoProfile','-NonInteractive','-File',str(R/'tools/dependencies/check_script_extender.ps1'),'-GamePath',str(GAME),'-OutputPath',str(W/'currency.json')]]
for project in projects:
    commands.append(['dotnet','build',str(binary_home/(project+'.csproj')),'-c','Release','--nologo','/m:1','/nodeReuse:false','-p:UseSharedCompilation=false','-p:ContinuousIntegrationBuild=true','-p:SourceRevisionId='+ref])
    if project!='Variants':
        command=['dotnet',str(binary_home/'bin/Release/net9.0'/(project+'.dll'))]
        if project=='VariantContract':command.extend([str(GAME),str(binary_home/'bin/Release/net481/ByzantineCataphractTest.dll')])
        commands.append(command)
commands.append(['dotnet',str(R/'tools/abi/AbiCheck/bin/Release/net9.0/AbiCheck.dll'),'--game',str(GAME),'--plugin',str(binary_home/'bin/Release/net481/ByzantineCataphractTest.dll'),'--native','--json',str(W/'candidate-abi.json')])
commands.append([sys.executable,'-X','utf8',str(binary_home/'check_session.py'),'--test'])
commands.append([sys.executable,'-X','utf8',str(H/'test_release.py'),'--out',str(W/'release_guards')])
try:
    for index,command in enumerate(commands):
        start=time.monotonic();result=subprocess.run(command,cwd=R,env=env,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,timeout=240,creationflags=subprocess.CREATE_NO_WINDOW)
        (W/f'step{index}.log').write_bytes(result.stdout);steps.append({'command':command,'exit_code':result.returncode,'seconds':time.monotonic()-start});print(result.stdout.decode(errors='replace')[-1600:],flush=True)
        assert persistent()==before,'Persistent environment changed; do not restore a stale PATH'
        if result.returncode:raise SystemExit(result.returncode)
        if index==0:assert json.loads((W/'currency.json').read_text(encoding='utf8'))['current']
    assert dependencies==pins(),'Dependency drift; candidate must be requalified'
    dll=binary_home/'bin/Release/net481/ByzantineCataphractTest.dll'
    (W/'qualification.json').write_text(json.dumps({'passed':True,'sourceCommit':ref,'sourceExport':exported,'dll':str(dll),'dll_sha256':sha(dll),'info':str(binary_home/'info.json'),'info_sha256':sha(binary_home/'info.json'),'checks':str(binary_home/'bin/Release/net9.0/Checks.dll'),'checks_sha256':sha(binary_home/'bin/Release/net9.0/Checks.dll'),'dependencyPins':dependencies,'currency':json.loads((W/'currency.json').read_text(encoding='utf8')),'state':'QUALIFIED_OFFLINE_NOT_INSTALLED'},indent=2)+'\n',encoding='utf8')
finally:
    after=persistent();(W/'result.json').write_text(json.dumps({'source':ref,'steps':steps,'dependency_pins':dependencies,'persistent_environment_unchanged':before==after,'safe_child_dotnet_defaults':True,'source_sha256':{p.name:sha(p) for p in H.iterdir() if p.is_file()},'status':'OFFLINE_ONLY_NATIVE_HOOK_CACHE_SAVE_RENDER_LAUNCH_ACCEPTANCE_PENDING'},indent=2)+'\n',encoding='utf8')
    assert before==after
