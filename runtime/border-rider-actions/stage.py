"""Fresh committed export/build/checks; never builds the shared dirty checkout."""
import argparse,subprocess,json,hashlib,tarfile,io,shutil,datetime,importlib.util
from pathlib import Path
R=Path(__file__).resolve().parents[2]
def run(cmd,out=None):
 p=subprocess.run([str(x) for x in cmd],cwd=R,capture_output=True,text=True,encoding='utf-8',errors='replace')
 if out:Path(out).write_text(p.stdout+'\n'+p.stderr,encoding='utf-8')
 if p.returncode:raise RuntimeError('Command failed: '+' '.join(map(str,cmd))+'\n'+p.stdout[-2500:]+'\n'+p.stderr[-1200:])
 return p.stdout
def sha(p):
 h=hashlib.sha256()
 with Path(p).open('rb') as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 return h.hexdigest()
def main():
 ap=argparse.ArgumentParser();ap.add_argument('--commit',required=True);ap.add_argument('--game',required=True);ap.add_argument('--out',required=True);a=ap.parse_args()
 commit=run(['git','rev-parse',a.commit]).strip();game=Path(a.game).resolve();out=Path(a.out).resolve();out.mkdir(parents=True,exist_ok=False)
 run(['pwsh','-NoProfile','-File',R/'tools/dependencies/check_script_extender.ps1','-GamePath',game,'-OutputPath',out/'currency-build.json'],out/'currency-build.txt')
 currency=json.loads((out/'currency-build.json').read_bytes());assert currency['passed']
 folder='runtime/border-rider-actions';source=out/'committed';source.mkdir()
 archive=subprocess.run(['git','archive',commit,folder],cwd=R,capture_output=True,check=True).stdout
 tarfile.open(fileobj=io.BytesIO(archive)).extractall(source,filter='data');own=source/folder
 # Author explicitly requires all coats/shields before another game test.
 # Run the gate from this committed export, not the shared working checkout.
 variant_gate=importlib.util.spec_from_file_location('br_committed_variant_gate',own/'variants_r166/contract.py');variant_module=importlib.util.module_from_spec(variant_gate);variant_gate.loader.exec_module(variant_module)
 assert not json.loads((own/'assets/variants.json').read_bytes()).get('synthetic_fixture'), 'Lifecycle fixture is never releasable artwork'
 variant_module.verify_complete(own/'assets',json.loads((own/'info.json').read_bytes())['Version'])
 refs={str(p.relative_to(game).as_posix()):sha(p) for p in [game/x for x in ['BepInEx/plugins/000shcdese/SHCDESE.dll','BepInEx/core/BepInEx.dll','BepInEx/core/MonoMod.RuntimeDetour.dll','BepInEx/core/MonoMod.Utils.dll','Stronghold Crusader Definitive Edition_Data/Managed/UnityEngine.dll','Stronghold Crusader Definitive Edition_Data/Managed/UnityEngine.CoreModule.dll','Stronghold Crusader Definitive Edition_Data/Managed/UnityEngine.ImageConversionModule.dll','Stronghold Crusader Definitive Edition_Data/Managed/Assembly-CSharp.dll','Stronghold Crusader Definitive Edition_Data/Managed/Noesis.NoesisGUI.dll']]}
 run(['dotnet','build',own/'BorderRiderActions.csproj','-c','Release','-v:q','--no-incremental',f'-p:GameDir={game}',f'-p:SourceRevisionId={commit}','-p:ContinuousIntegrationBuild=true',f'-p:PathMap={source}=/_/'],out/'build.txt')
 run(['dotnet','run','--project',own/'checks/Checks.csproj','--',game,'test',own/'assets'],out/'checks-assets.txt')
 run(['dotnet','run','--project',own/'checks/Checks.csproj','--','lifecycle',out/'lifecycle-fixture'],out/'checks-lifecycle.txt')
 run(['dotnet','run','--project',own/'checks/Checks.csproj','--','r166-variants'],out/'checks-variant-runtime.txt')
 run(['dotnet','run','--project',own/'variants_r166/StateChecks.csproj','-c','Release'],out/'checks-variant-pools.txt')
 contract=own/'assets/layer-contract.tsv';assert contract.is_file(),'R164 requires the complete corrected bank, not the old failed R138 atlases or a partial proof'
 candidate=out/'candidate';candidate.mkdir();shutil.copytree(own/'assets',candidate/'art');shutil.copyfile(own/'info.json',candidate/'info.json');shutil.copyfile(own/'bin/Release/net481/ByzantineBorderRiderActions.dll',candidate/'ByzantineBorderRiderActions.dll')
 run(['dotnet',R/'tools/abi/AbiCheck/bin/Release/net9.0/AbiCheck.dll','--game',game,'--plugin',candidate/'ByzantineBorderRiderActions.dll','--native','--quiet','--json',out/'candidate-abi.json'],out/'candidate-abi.txt')
 files={p.relative_to(candidate).as_posix():sha(p) for p in candidate.rglob('*') if p.is_file()}
 preview_hash=(candidate/'art/preview.sha256').read_text().strip();assert preview_hash==sha(game/'BepInEx/plugins/ByzantinePreview/ByzantinePreview.dll')
 version=json.loads((own/'info.json').read_bytes())['Version']
 plan=dict(schema='border_rider_art_install/1',version=version,source_commit=commit,built_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),game=str(game),preview_sha256=preview_hash,se_sha256=currency['installedSha256'].lower(),reference_hashes=refs,files=files,source_checks=dict(assets='checks-assets.txt',lifecycle='checks-lifecycle.txt',abi='candidate-abi.json'),acceptance='pending author; no game launch')
 (out/'plan.json').write_text(json.dumps(plan,indent=2)+'\n');print('STAGED COMMITTED',commit,'files',len(files),'DLL',files['ByzantineBorderRiderActions.dll'])
if __name__=='__main__':main()
