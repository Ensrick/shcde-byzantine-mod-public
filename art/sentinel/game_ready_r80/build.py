"""Build the scoped selector from an isolated committed source export."""
import argparse,hashlib,json,subprocess,tarfile
from pathlib import Path
H=Path(__file__).resolve().parent;REPO=H.parents[2]
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
def run(cmd,log,red=False):
 r=subprocess.run(list(map(str,cmd)),capture_output=True,text=True,encoding='utf-8',errors='replace')
 log.write_text(r.stdout+r.stderr,encoding='utf-8')
 assert (r.returncode!=0 if red else r.returncode==0),(log,(r.stdout+r.stderr)[-3000:])
def main():
 p=argparse.ArgumentParser();p.add_argument('--commit',required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args()
 out=a.out.resolve();base=json.loads((out/'baseline/baseline.json').read_text());game=Path(base['game']);commit=subprocess.check_output(['git','-C',str(REPO),'rev-parse',a.commit],text=True).strip()
 build=out/('build_'+commit[:12]);build.mkdir(exist_ok=False)
 paths=['art/sentinel/game_ready_r80','tools/abi/AbiCheck','tools/abi/install_abi_migration.py','tools/game_install/install_lock.py','tools/dependencies/check_script_extender.ps1','runtime/icon-bearer/checks/check_dependency_stack.ps1']
 run(['git','-C',REPO,'archive','--format=tar','-o',build/'source.tar',commit,'--',*paths],build/'archive.log')
 delta=build/'source';delta.mkdir()
 with tarfile.open(build/'source.tar') as t:t.extractall(delta,filter='data')
 own=delta/'art/sentinel/game_ready_r80';baseline=out/'baseline/ByzantineUnits.dll'
 assert sha(game/'BepInEx/plugins/ByzantineUnits/ByzantineUnits.dll')==base['dll_sha256'],'Installed Units advanced'
 run(['pwsh','-NoProfile','-File',delta/'runtime/icon-bearer/checks/check_dependency_stack.ps1','-GamePath',game,'-OutputPath',build/'dependency_stack.json'],build/'dependency_stack.log')
 for name in ('Helper','Tool'):
  run(['dotnet','build',own/(name+'.csproj'),'-c','Release','--nologo','--no-incremental',f'-p:BaselineDLL={baseline}',f'-p:BaseIntermediateOutputPath={build/name}/obj/','-o',build/name],build/(name+'_build.log'))
 run(['dotnet','build',delta/'tools/abi/AbiCheck/AbiCheck.csproj','-c','Release','--nologo'],build/'abi_build.log')
 tool=build/'Tool/SentinelR80Tool.dll';helper=build/'Helper/SentinelR80Helper.dll';candidate=build/'ByzantineUnits.dll'
 run(['dotnet',tool,'patch',game,baseline,helper,candidate],build/'patch.log')
 run(['dotnet',tool,'scope',game,baseline,candidate,build/'scope.json',helper],build/'scope.log')
 run(['dotnet',tool,'corruption',game,baseline,candidate,build/'corruption',helper],build/'corruption.log')
 run(['dotnet',tool,'sequence',game,baseline,build/'sequence_RED.json'],build/'sequence_RED.log',red=True)
 assert json.loads((build/'sequence_RED.json').read_text())['failures']>0
 run(['dotnet',tool,'sequence',game,candidate,build/'sequence.json'],build/'sequence.log')
 run(['dotnet',tool,'melee',game,baseline,candidate,build/'melee_preserved.json'],build/'melee_preserved.log')
 run(['dotnet',tool,'pipeline',game,candidate,build/'selector_pipeline.json'],build/'selector_pipeline.log')
 abi=delta/'tools/abi/AbiCheck/bin/Release/net9.0/AbiCheck.dll'
 cmd=['dotnet',abi,'--game',game,'--native','--quiet','--json',build/'abi_candidate.json','--env',candidate,'--plugin',candidate]
 for file in (game/'BepInEx/plugins').rglob('*.dll'):
  if file==game/'BepInEx/plugins/ByzantineUnits/ByzantineUnits.dll' or '000shcdese' in file.parts:continue
  cmd+=['--plugin',file]
 run(cmd,build/'abi_candidate.log')
 assert json.loads((build/'abi_candidate.json').read_text())['Summary']['Broken']==0
 plan={'schema':'sentinel_r80_committed_build/1','repo':str(REPO),'source_commit':commit,'version':'0.1.60.3','game':str(game),'build':str(build),'baseline_dll_sha256':base['dll_sha256'],'native_sha256':json.loads((build/'abi_candidate.json').read_text())['NativeSha256'],'candidate_dll_sha256':sha(candidate),'candidate':str(candidate),'tool':str(tool),'helper':str(helper),'abi':str(abi),'dependency_checker':str(delta/'runtime/icon-bearer/checks/check_dependency_stack.ps1'),'installer':str(own/'install.py'),'guard':str(delta/'tools/abi/install_abi_migration.py'),'lock':str(delta/'tools/game_install/install_lock.py'),'stack':json.loads((build/'dependency_stack.json').read_text()),'tool_hashes':{str(file):sha(file) for file in [tool,helper,abi,own/'install.py',delta/'tools/abi/install_abi_migration.py',delta/'tools/game_install/install_lock.py',delta/'runtime/icon-bearer/checks/check_dependency_stack.ps1',delta/'tools/dependencies/check_script_extender.ps1']}}
 (out/'build_plan.json').write_text(json.dumps(plan,indent=2)+'\n')
 run([__import__('sys').executable,own/'install.py','--test'],build/'installer_fixtures.log')
 print('R80 COMMITTED BUILD PASS',commit[:12],sha(candidate))
if __name__=='__main__':main()
