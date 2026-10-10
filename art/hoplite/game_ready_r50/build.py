"""Reproduce the exact scoped DLL from an isolated committed recipe export."""
import argparse,hashlib,json,subprocess,tarfile,sys
from pathlib import Path
H=Path(__file__).resolve().parent;ROOT=H.parents[2]
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def read(p):return json.loads(Path(p).read_bytes())
def run(cmd,log,red=False):
 with log.open('wb') as f:r=subprocess.run(list(map(str,cmd)),stdout=f,stderr=subprocess.STDOUT,creationflags=subprocess.CREATE_NO_WINDOW)
 assert (r.returncode!=0 if red else r.returncode==0),(log,r.returncode)
ap=argparse.ArgumentParser();ap.add_argument('--commit',required=True);a=ap.parse_args();data=read(H/'inputs.json');OUT=Path(data['external_out']);base=read(OUT/'baseline.json');game=Path(data['game']);commit=subprocess.check_output(['git','rev-parse',a.commit],cwd=ROOT,text=True).strip();build=OUT/('build_'+commit[:12]);build.mkdir(exist_ok=False)
paths=['art/hoplite/game_ready_r50','art/hoplite/game_ready_r1/check.py','tools/abi/AbiCheck','tools/abi/install_abi_migration.py','tools/game_install/install_lock.py','tools/dependencies/check_script_extender.ps1','runtime/icon-bearer/checks/check_dependency_stack.ps1']
run(['git','archive','--format=tar','-o',build/'source.tar',commit,'--',*paths],build/'archive.log');src=build/'source';src.mkdir()
with tarfile.open(build/'source.tar') as t:t.extractall(src,filter='data')
own=src/'art/hoplite/game_ready_r50';baseline=OUT/'baseline/ByzantinePreview.dll';assert sha(game/'BepInEx/plugins/ByzantinePreview/ByzantinePreview.dll')==base['plugin_dll_sha256'],'Live Preview advanced before build'
run(['pwsh','-NoProfile','-File',src/'runtime/icon-bearer/checks/check_dependency_stack.ps1','-GamePath',game,'-OutputPath',build/'dependency_stack.json'],build/'dependency_stack.log')
for name in ('Helper','Tool','Test'):
 run(['dotnet','build',own/(name+'.csproj'),'-c','Release','--nologo','--no-incremental',f'-p:BaselineDLL={baseline}',f'-p:GameDir={game}',f'-p:BaseIntermediateOutputPath={build/name}/obj/',f'-p:PathMap={src}=/_/',f'-p:SourceRevisionId={commit}','-o',build/name],build/(name+'_build.log'))
run(['dotnet','build',src/'tools/abi/AbiCheck/AbiCheck.csproj','-c','Release','--nologo'],build/'abi_build.log')
tool=build/'Tool/HopliteR50Tool.dll';helper=build/'Helper/HopliteR50Helper.dll';candidate=build/'ByzantinePreview.dll';tests=build/'Test/HopliteR50Tests.exe';abi=src/'tools/abi/AbiCheck/bin/Release/net9.0/AbiCheck.dll'
run(['dotnet',tool,'patch',game,baseline,helper,candidate,'0.1.8.1'],build/'patch.log');run(['dotnet',tool,'scope',game,baseline,candidate,build/'scope.json'],build/'scope.log')
run([tests,baseline],build/'sequence_RED.log',True);run([tests,candidate],build/'sequence_GREEN.log')
cmd=['dotnet',abi,'--game',game,'--native','--quiet','--json',build/'abi_candidate.json','--env',candidate,'--plugin',candidate]
for file in (game/'BepInEx/plugins').rglob('*.dll'):
 if file==game/'BepInEx/plugins/ByzantinePreview/ByzantinePreview.dll' or '000shcdese' in file.parts:continue
 cmd+=['--plugin',file]
run(cmd,build/'abi_candidate.log');report=read(build/'abi_candidate.json');assert report['Summary']['Broken']==0 and report['NativeSha256'].lower()==base['native_sha256']
plan={'schema':'hoplite_r50_committed_build/1','repo':str(ROOT),'source_commit':commit,'version':'0.1.9','game':str(game),'build':str(build),'baseline_dll_sha256':sha(baseline),'native_sha256':base['native_sha256'],'candidate_dll_sha256':sha(candidate),'candidate':str(candidate),'tool':str(tool),'helper':str(helper),'tests':str(tests),'abi':str(abi),'dependency_checker':str(src/'runtime/icon-bearer/checks/check_dependency_stack.ps1'),'installer':str(own/'install.py'),'guard':str(src/'tools/abi/install_abi_migration.py'),'lock':str(src/'tools/game_install/install_lock.py'),'stack':read(build/'dependency_stack.json')}
plan['tool_hashes']={str(p):sha(p) for p in (tool,helper,tests,abi,own/'install.py',own/'check.py',src/'tools/abi/install_abi_migration.py',src/'tools/game_install/install_lock.py',src/'runtime/icon-bearer/checks/check_dependency_stack.ps1',src/'tools/dependencies/check_script_extender.ps1')};(OUT/'build_plan.json').write_text(json.dumps(plan,indent=2)+'\n',encoding='utf-8');print('COMMITTED BUILD PASS',commit,sha(candidate),flush=True)
