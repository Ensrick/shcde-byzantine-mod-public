"""Build/check the idle-test providers only from an isolated committed export."""
import argparse
import datetime
import hashlib
import io
import json
import shutil
import subprocess
import sys
import tarfile
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2]
p=argparse.ArgumentParser();p.add_argument('--commit',required=True);p.add_argument('--out',type=Path,required=True);p.add_argument('--game',type=Path,required=True);p.add_argument('--build-folder',default='committed_build_v2');a=p.parse_args()
assert Path(a.build_folder).name==a.build_folder
base=a.out;plan=json.loads((base/'plan.json').read_bytes());package=base/'standing/package';out=base/'standing'/a.build_folder;out.mkdir(exist_ok=False)
commit=subprocess.check_output(['git','-C',str(ROOT),'rev-parse',a.commit],text=True).strip()
data=subprocess.check_output(['git','-C',str(ROOT),'archive',commit,'runtime/team-heraldry','runtime/icon-bearer/src/SpriteScale.cs','runtime/units/fire-startup-check','art/team_heraldry/game_r4'])
export=out/'export';export.mkdir();tarfile.open(fileobj=io.BytesIO(data)).extractall(export,filter='data')
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
recipe_files=['render_standing.py','run_standing.py','pack_standing.py','render_hoplite.py','render_sentinel.py','render_vanguard.py','render_icon.py','finish_group.py']
for name in recipe_files:
    live=HERE/name;arch=export/'art/team_heraldry/game_r4'/name
    assert live.read_bytes().replace(b'\r\n',b'\n')==arch.read_bytes().replace(b'\r\n',b'\n'),('Render recipe differs from committed source',name)
art=json.loads((package/'asset_receipt.json').read_bytes())
assert art['pages']==111 and art['sourceFrames']==1408 and art['rules']==304 and not art['approved']
for name,hash in art['assets'].items():assert sha(package/name)==hash,('Packed asset changed',name)
for path,hash in plan['installed_assemblies'].items():assert sha(a.game/path)==hash,('Installed provider baseline changed',path)
checks={}
def run(label,command):
    proc=subprocess.run(command,capture_output=True,text=True,encoding='utf-8',errors='replace');(out/(label+'.log')).write_text(proc.stdout+proc.stderr)
    assert proc.returncode==0,(label,proc.returncode,(out/(label+'.log')))
    checks[label]={'exit':0,'log_sha256':sha(out/(label+'.log')),'last_lines':(proc.stdout+proc.stderr).splitlines()[-3:]}
    print('PASS',label,flush=True)
common=['-c','Release','--no-incremental',f'-p:SourceRevisionId={commit}','-p:ContinuousIntegrationBuild=true',f'-p:PathMap={export}=/_/',f'-p:GameDir={a.game}']
for name in ('PolicyChecks','RuntimeChecks','StandingChecks','InstalledSentinelDeaths'):
    project=export/f'runtime/team-heraldry/tests/{name}.csproj';folder=out/'checks'/name
    run('build_'+name,['dotnet','build',str(project),*common,'-o',str(folder),'-v','quiet'])
    if name!='InstalledSentinelDeaths':run(name,['dotnet',str(folder/(name+'.dll'))])
run('matte',[sys.executable,str(export/'runtime/team-heraldry/tests/matte_checks.py')])
bundle=out/'bundle';bundle.mkdir()
run('build_helper',['dotnet','build',str(export/'runtime/team-heraldry/HeraldryRuntime.csproj'),*common,'-o',str(out/'helper'),'-v','quiet'])
shutil.copy2(out/'helper/ByzantineTeamHeraldry.dll',bundle/'ByzantineTeamHeraldry.dll')
run('build_graft',['dotnet','build',str(export/'runtime/team-heraldry/tools/Graft.csproj'),*common,'-o',str(out/'graft'),'-v','quiet'])
providers=[('ByzantinePreview','0.1.10','Preview'),('ByzantineUnits','0.1.69','Units'),('ByzantineIconBearerController','0.1.8','Icon')]
rows=[]
for name,version,kind in providers:
    prior=base/f'baseline/BepInEx/plugins/{name}/{name}.dll';candidate=bundle/(name+'.dll');scope=out/(name+'.scope.json')
    run('graft_'+kind,['dotnet',str(out/'graft/Graft.dll'),str(prior),str(bundle/'ByzantineTeamHeraldry.dll'),str(candidate),version,str(scope),kind])
    target=f'BepInEx/plugins/{name}/{name}.dll';rows.append({'target':target,'source':candidate.name,'sha256':sha(candidate),'replaces':plan['installed_assemblies'][target],'sourceCommit':commit,'version':version})
    info=json.loads((prior.parent/'info.json').read_bytes());info['Version']=version;info['Description']+='; temporary standing/idle R3 team-color test (author verdict pending).'
    file=bundle/(name+'.info.json');file.write_text(json.dumps(info,indent=2)+'\n');target=f'BepInEx/plugins/{name}/info.json'
    rows.append({'target':target,'source':file.name,'sha256':sha(file),'replaces':plan['installed_assemblies'][target],'sourceCommit':commit,'version':version})
rows.append({'target':'BepInEx/plugins/ByzantineTeamHeraldry/ByzantineTeamHeraldry.dll','source':'ByzantineTeamHeraldry.dll','sha256':sha(bundle/'ByzantineTeamHeraldry.dll'),'sourceCommit':commit,'version':'0.1.0'})
for file in package.iterdir():
    if not file.is_file():continue
    source='assets/'+file.name;(bundle/'assets').mkdir(exist_ok=True);shutil.copy2(file,bundle/source)
    rows.append({'target':'BepInEx/plugins/ByzantineTeamHeraldry/'+file.name,'source':source,'sha256':sha(file),'sourceCommit':commit,'version':'standing-r4'})
(bundle/'new-files.json').write_text(json.dumps(rows,indent=1)+'\n')
run('InstalledSentinelDeaths',['dotnet',str(out/'checks/InstalledSentinelDeaths/InstalledSentinelDeaths.dll'),str(bundle/'ByzantineUnits.dll'),str(base/'baseline/BepInEx/plugins/ByzantineUnits/units/Sentinel/body_archer/frames.tsv'),str(out/'sentinel_death_cases.json')])
run('build_fire_startup',['dotnet','build',str(export/'runtime/units/fire-startup-check/Checks.csproj'),*common,'-o',str(out/'checks/FireStartup'),'-v','quiet'])
run('FireStartup',['dotnet',str(out/'checks/FireStartup/Checks.dll'),str(bundle/'ByzantineUnits.dll'),str(a.game),str(out/'fire_startup.json')])
receipt={'sourceCommit':commit,'builtFromIsolatedExport':True,'nativeHooksAdded':False,'nativeWritesAdded':False,'scope':'Author-selected temporary standing/idle color test','asset_receipt_sha256':sha(package/'asset_receipt.json'),'checks':checks,'scopes':{name:json.loads((out/(name+'.scope.json')).read_bytes()) for name,_,_ in providers},'passed':True,'installed':False,'liveAcceptance':'pending','builtAtUtc':datetime.datetime.now(datetime.timezone.utc).isoformat()}
(out/'build_receipt.json').write_text(json.dumps(receipt,indent=1)+'\n')
print('COMMITTED BUILD PASS',commit,len(rows),'guarded bundle files',flush=True)
