"""Build an isolated exact-installed-source release with the committed R122 delta."""
import hashlib,json,shutil,subprocess,sys,time
from pathlib import Path
HERE=Path(__file__).resolve().parent;REPO=HERE.parents[2]
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest().upper()
record=REPO/'runtime/units/installed.json';receipt=json.loads(record.read_text(encoding='utf-8-sig'))
game=Path(receipt['game']);target=game/'BepInEx/plugins/ByzantineUnits';baseline=Path(receipt['buildFolder'])
assert receipt['version']=='0.1.55','Installed release changed; re-audit required'
root=Path(json.loads((HERE/'plan.json').read_text())['output'])
run=Path('C:/Users/danjo/AppData/Local/Temp')/('shcde-vanguard-r122-'+time.strftime('%Y%m%d-%H%M%S'))
source=run/'src';shutil.copytree(baseline,source,ignore=shutil.ignore_patterns('bin','obj'))
commit=subprocess.check_output(['git','rev-parse','HEAD'],cwd=REPO,text=True).strip()
def committed(rel):return subprocess.check_output(['git','show',commit+':'+rel],cwd=REPO)
patch=run/'apply_runtime.py';patch.write_bytes(committed('art/vanguard/game_ready_r122/apply_runtime.py'))
subprocess.run([sys.executable,str(patch),str(source)],check=True)
units=source/'runtime/units'
(units/'src/VanguardAnimation.cs').write_bytes(committed('runtime/units/src/VanguardAnimation.cs'))
for rel in ['src/UnitsPlugin.cs','ByzantineUnits.csproj','info.json']:
    p=units/rel;s=p.read_text(encoding='utf-8-sig');assert '0.1.55' in s;p.write_text(s.replace('0.1.55','0.1.56'),encoding='utf-8')
p=units/'checks/UnitsChecks.csproj';s=p.read_text(encoding='utf-8-sig');assert 'VanguardAnimation.cs' not in s
p.write_text(s.replace('</Project>','<ItemGroup><Compile Include="../src/VanguardAnimation.cs" Link="VanguardAnimation.cs" /></ItemGroup></Project>'),encoding='utf-8')
p=units/'checks/Program.cs';s=p.read_text(encoding='utf-8-sig')
old='vanguard.MaxArtSlot == 3195;'
assert s.count(old)==1
p.write_text(s.replace(old,'clips[2].Last == 3195 && vanguard.MaxArtSlot == VanguardAnimation.MaxSlot;'),encoding='utf-8')
(source/'Directory.Build.props').write_text('<Project><PropertyGroup><PathMap>$(MSBuildThisFileDirectory)=/_/</PathMap><DebugType>none</DebugType><DebugSymbols>false</DebugSymbols></PropertyGroup></Project>')
for rel in ['art/vanguard/game_ready_r122/checks/Checks.csproj','art/vanguard/game_ready_r122/checks/Program.cs']:
    p=source/rel;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(committed(rel))
for project in ['ByzantineUnits.csproj','checks/UnitsChecks.csproj']:
    log=run/(project.replace('/','_')+'.log')
    with log.open('w') as f:r=subprocess.run(['dotnet','build',str(units/project),'-c','Release','--nologo','--no-incremental','-p:GameDir='+str(game)],stdout=f,stderr=subprocess.STDOUT)
    output=log.read_text();assert r.returncode==0 and '0 Warning(s)' in output,output
    print('BUILD PASS',project,flush=True)
dll=units/'bin/Release/net481/ByzantineUnits.dll'
report=run/'compiled_scope.json'
with (run/'scope.log').open('w') as f:r=subprocess.run(['dotnet','run','--project',str(source/'art/vanguard/game_ready_r122/checks/Checks.csproj'),'-c','Release','-p:GameDir='+str(game),'--',str(target/'ByzantineUnits.dll'),str(dll),str(game),str(report)],stdout=f,stderr=subprocess.STDOUT)
assert r.returncode==0,(run/'scope.log').read_text()
print((run/'scope.log').read_text(),flush=True)
plan=dict(version='0.1.56',sourceCommit=commit,source=str(source),run=str(run),units=str(units),dll=str(dll),info=str(units/'info.json'),dllSha256=sha(dll),baselineDllSha256=sha(target/'ByzantineUnits.dll'),baselineRecordSha256=sha(record),compiledScope=str(report),gameStarted=False)
(root/'build.json').write_text(json.dumps(plan,indent=2)+'\n');print('BUILD READY',plan,flush=True)
