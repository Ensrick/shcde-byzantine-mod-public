"""Qualify retained Cat0.1.0 for Units0.1.79; stage only two binding files, no install."""
import argparse,hashlib,json,os,subprocess,sys,winreg
from pathlib import Path
HERE=Path(__file__).resolve().parent
PREFIX='BepInEx/plugins/ByzantineCataphractTest/'
REVISION='units-0.1.79-binding-1'
def need(ok,why):
 if not ok:raise ValueError(why)
def read(p):return json.loads(Path(p).read_text(encoding='utf-8-sig'))
def sha(p):
 h=hashlib.sha256()
 with Path(p).open('rb') as f:
  for b in iter(lambda:f.read(1024*1024),b''):h.update(b)
 return h.hexdigest()
def pin(p):
 p=Path(p).resolve();return dict(path=str(p),bytes=p.stat().st_size,sha256=sha(p))
def exact(p,digest):need(sha(p)==digest,'Changed input: '+str(p))
def registry():
 result=[]
 for hive,path in [(winreg.HKEY_CURRENT_USER,'Environment'),(winreg.HKEY_LOCAL_MACHINE,r'SYSTEM\CurrentControlSet\Control\Session Manager\Environment')]:
  with winreg.OpenKey(hive,path) as k:rows=[winreg.EnumValue(k,i) for i in range(winreg.QueryInfoKey(k)[1])]
  result.append(hashlib.sha256(json.dumps(sorted(rows),ensure_ascii=True).encode()).hexdigest())
 return result
def save(p,data):
 with Path(p).open('x',encoding='utf-8') as f:json.dump(data,f,indent=2);f.write('\n')
def original(game,manifest,recipe):
 exact(manifest,recipe['originalManifestSha256']);rows=read(manifest)
 need(len(rows)==234 and len({r['target'] for r in rows})==234,'Original234 domain')
 root=game/'BepInEx/plugins/ByzantineCataphractTest';actual={p.relative_to(game).as_posix() for p in root.rglob('*') if p.is_file()}
 need(actual=={r['target'] for r in rows},'Foreign/missing Cat file')
 for r in rows:
  need(r['target'].startswith(PREFIX) and '..' not in r['target'],'Unsafe original target');exact(game/r['target'],r['sha256'].lower())
 return rows
def metadata(old_units,inventory,new_hash,recipe):
 need(new_hash==recipe['newUnitsSha256'] and old_units.strip().decode('ascii')==recipe['oldUnitsSha256'],'Wrong/stale Units binding')
 new_units=old_units.replace(recipe['oldUnitsSha256'].encode(),new_hash.encode())
 old_sha=hashlib.sha256(old_units).hexdigest();new_sha=hashlib.sha256(new_units).hexdigest()
 old_entry=old_sha.encode()+b'\tunits.sha256';need(inventory.count(old_entry)==1,'Binding inventory entry changed')
 new_inventory=inventory.replace(old_entry,new_sha.encode()+b'\tunits.sha256')
 need(new_inventory!=inventory and new_units!=old_units,'No binding change')
 return {'art/units.sha256':new_units,'art/sha256.tsv':new_inventory}
def stage(game,manifest,candidate,new_hash,recipe):
 rows=original(game,manifest,recipe);root=game/'BepInEx/plugins/ByzantineCataphractTest'
 exact(candidate,new_hash);need(new_hash==recipe['newUnitsSha256'],'Wrong candidate Units')
 payload=metadata((root/'art/units.sha256').read_bytes(),(root/'art/sha256.tsv').read_bytes(),new_hash,recipe)
 return rows,payload
def source(repo,ref,recipe):
 need(len(ref)==40 and all(c in '0123456789abcdef' for c in ref),'Committed recipe ref required')
 for p in sorted(HERE.iterdir()):
  if p.is_file():
   rel=p.relative_to(repo).as_posix();raw=subprocess.check_output(['git','-C',str(repo),'show',ref+':'+rel]);need(p.read_bytes().replace(b'\r\n',b'\n')==raw,'Uncommitted recipe: '+rel)
 for rel in recipe['unchangedSourceFiles']:
  old=subprocess.check_output(['git','-C',str(repo),'show',recipe['oldUnitsSource']+':'+rel]);new=subprocess.check_output(['git','-C',str(repo),'show',recipe['newUnitsSource']+':'+rel]);need(old==new,'Bridge source changed: '+rel)
def contracts(dotnet,checks,units,managed,out,env):
 # Checks derives the game's managed path from Units; copy only these two metadata inputs.
 alias=out/'game/BepInEx/plugins/ByzantineUnits/ByzantineUnits.dll';alias.parent.mkdir(parents=True)
 native=out/'game/Stronghold Crusader Definitive Edition_Data/Managed/Assembly-CSharp.dll';native.parent.mkdir(parents=True)
 alias.write_bytes(units.read_bytes());native.write_bytes(managed.read_bytes());need(sha(alias)==sha(units) and sha(native)==sha(managed),'Contract input copy changed')
 argv=[str(dotnet),'exec','--fx-version','9.0.13',str(checks),str(alias)]
 p=subprocess.run(argv,env=env,capture_output=True,timeout=60,creationflags=subprocess.CREATE_NO_WINDOW)
 (out/'stdout.txt').write_bytes(p.stdout);(out/'stderr.txt').write_bytes(p.stderr)
 save(out/'exit.json',dict(argv=argv,rawExit=p.returncode,units=pin(units),managed=pin(managed)))
 need(p.returncode==0 and b'production clock/private actual-metadata checks' in p.stdout,'Actual contract checks failed')
 return dict(exit=pin(out/'exit.json'),stdout=pin(out/'stdout.txt'),stderr=pin(out/'stderr.txt'))
def qualify(a,recipe):
 repo=Path(a.repo).resolve();game=Path(a.game).resolve();bundle=Path(a.original_bundle).resolve();out=Path(a.out).resolve();out.mkdir(parents=True,exist_ok=False)
 source(repo,a.source_ref,recipe);environment=registry();qpath=bundle.parent/'qualification1/qualification.json';exact(qpath,recipe['originalQualificationSha256']);q=read(qpath)
 need(q['sourceCommit']==recipe['catSource'] and q['dll_sha256']==recipe['catDllSha256'],'Original Cat qualification')
 # Real installed baseline and all original241 assembly dependencies, not substituted fixture assemblies.
 dependencies={rel:pin(game/rel) for rel in q['dependencyPins']}
 for rel,row in dependencies.items():need(row['sha256']==q['dependencyPins'][rel],'Baseline dependency drift: '+rel)
 for rel,digest in q['sourceExport'].items():
  raw=subprocess.check_output(['git','-C',str(repo),'show',q['sourceCommit']+':'+rel]);need(hashlib.sha256(raw).hexdigest()==digest,'Original source export drift: '+rel)
 candidate=Path(a.units).resolve();rows,payload=stage(game,bundle/'new-files.json',candidate,recipe['newUnitsSha256'],recipe)
 checks=Path(q['dll']).parents[3]/'checks/bin/Release/net9.0/Checks.dll'
 for name,digest in recipe['checksFiles'].items():exact(checks.with_name(name),digest)
 old=game/'BepInEx/plugins/ByzantineUnits/ByzantineUnits.dll';exact(old,recipe['oldUnitsSha256'])
 env=os.environ.copy();(out/'temp').mkdir();env.update(DOTNET_ADD_GLOBAL_TOOLS_TO_PATH='false',DOTNET_GENERATE_ASPNET_CERTIFICATE='false',DOTNET_CLI_HOME=str(Path(a.cli_home).resolve()),TEMP=str(out/'temp'),TMP=str(out/'temp'))
 managed=game/'Stronghold Crusader Definitive Edition_Data/Managed/Assembly-CSharp.dll'
 actual=[contracts(Path(a.dotnet),checks,u,managed,out/n,env) for n,u in [('units0177',old),('units0179',candidate)]]
 # Qualified clock metadata binds exact candidate; it proves finite UnitSprites bodies, not coexistence.
 cq=repo/recipe['clockMetadata'];exact(cq,recipe['clockMetadataSha256']);cm=read(cq)
 need(cm['passed'] and cm['publicApiPreserved'] and any(r['type']=='ByzantineUnits.UnitSprites' and r['equal'] for r in cm['selectedUnchangedTypes']),'Clock metadata proof absent')
 package=out/'package';package.mkdir();new=[];expected=[]
 for rel,data in payload.items():
  target=PREFIX+rel;dest=package/'ByzantineCataphractTest'/rel;dest.parent.mkdir(parents=True,exist_ok=True);dest.write_bytes(data)
  before=sha(game/target);digest=sha(dest);new.append(dict(target=target,source=dest.relative_to(package).as_posix(),sha256=digest,replaces=before,sourceCommit=a.source_ref,version='0.1.0+'+REVISION));expected.append(dict(Target=str(game/target),Before=before.upper(),Candidate=digest.upper()))
 save(package/'new-files.json',new);save(package/'EXPECTED_TARGETS.json',dict(Game=str(game),Rows=expected))
 need(original(game,bundle/'new-files.json',recipe)==rows,'Original files changed during qualification')
 for row in dependencies.values():need(pin(row['path'])==row,'Dependency changed during qualification')
 need(registry()==environment,'Persistent environment values/types changed')
 result=dict(passed=True,state='QUALIFIED_TWO_FILE_BINDING_NOT_INSTALLED',revision=REVISION,sourceCommit=a.source_ref,recipe=pin(HERE/'recipe.json'),qualifier=pin(__file__),originalQualification=pin(qpath),originalManifest=pin(bundle/'new-files.json'),retainedCatDll=pin(game/(PREFIX+'ByzantineCataphractTest.dll')),retainedCatInfo=pin(game/(PREFIX+'info.json')),originalFileCount=234,unchangedOriginalFiles=232,oldUnits=pin(old),newUnits=pin(candidate),actualContractChecks=actual,clockMetadata=pin(cq),dependencyPins=list(dependencies.values()),persistentEnvironmentBeforeAndAfter=environment,manifest=pin(package/'new-files.json'),expectedTargets=pin(package/'EXPECTED_TARGETS.json'),payloads=[pin(package/r['source']) for r in new],installed=False,nativeCoexistencePending=True,authorAcceptance=False)
 save(out/'QUALIFICATION.json',result);print(json.dumps(pin(out/'QUALIFICATION.json')))
def extend(a,recipe):
 qualified=Path(a.qualification).resolve();q=read(qualified);need(q['passed'] and q['revision']==REVISION and not q['installed'],'Closed dependent qualification required')
 need(q['retainedCatDll']['sha256']==recipe['catDllSha256'] and q['newUnits']['sha256']==recipe['newUnitsSha256'],'Qualified binding identity changed')
 for p in [q['recipe'],q['qualifier']]+q['dependencyPins']:need(pin(p['path'])==p,'Qualified source/dependency changed')
 game=Path(q['retainedCatDll']['path']).parents[3]
 for name in ['originalManifest','originalQualification']:
  p=q[name];need(pin(p['path'])==p,'Original qualification/manifest changed')
 exact(q['originalQualification']['path'],recipe['originalQualificationSha256']);original(game,Path(q['originalManifest']['path']),recipe)
 for name in ['manifest','expectedTargets']:
  p=q[name];need(pin(p['path'])==p,'Qualified package changed')
 for p in q['payloads']:need(pin(p['path'])==p,'Qualified payload changed')
 base=Path(a.i3_bundle).resolve();exact(base/'new-files.json',recipe['i3ManifestSha256']);exact(base/'EXPECTED_TARGETS.json',recipe['i3ExpectedSha256'])
 out=Path(a.out).resolve();out.mkdir(parents=True,exist_ok=False);rows=read(base/'new-files.json');expected=read(base/'EXPECTED_TARGETS.json')
 need(len(rows)==5 and len(expected['Rows'])==5,'Exact I3 five required')
 add=read(q['manifest']['path']);need(len(add)==2 and {r['target'] for r in add}=={PREFIX+'art/units.sha256',PREFIX+'art/sha256.tsv'},'Only binding pair may extend')
 pair=metadata((game/(PREFIX+'art/units.sha256')).read_bytes(),(game/(PREFIX+'art/sha256.tsv')).read_bytes(),recipe['newUnitsSha256'],recipe)
 for r in add:
  need(r['sourceCommit']==q['sourceCommit'] and r['version']=='0.1.0+'+REVISION and r['replaces']==sha(game/r['target']),'Binding pair provenance/preimage changed')
  need((Path(q['manifest']['path']).parent/r['source']).read_bytes()==pair[r['target'][len(PREFIX):]],'Binding pair differs from exact two-file revision')
 additional=read(q['expectedTargets']['path']);need(Path(expected['Game']).resolve()==game==Path(additional['Game']).resolve(),'Expected game mismatch')
 admitted={(str(Path(r['Target']).resolve()).casefold(),r['Before'],r['Candidate']) for r in expected['Rows']+additional['Rows']}
 actual={(str((game/r['target']).resolve()).casefold(),r['replaces'].upper(),r['sha256'].upper()) for r in rows+add}
 need(len(admitted)==7 and len(expected['Rows']+additional['Rows'])==7 and admitted==actual,'Combined expected target domain mismatch')
 for root,part in [(base,rows),(Path(q['manifest']['path']).parent,add)]:
  for r in part:
   src=(root/r['source']).resolve();need(src.is_relative_to(root) and '..' not in r['source'],'Unsafe package path');exact(src,r['sha256']);dest=out/r['source'];dest.parent.mkdir(parents=True,exist_ok=True);dest.write_bytes(src.read_bytes())
 expected['Rows']+=read(q['expectedTargets']['path'])['Rows'];need(len({r['target'] for r in rows+add})==7,'Combined target collision')
 save(out/'new-files.json',rows+add);save(out/'EXPECTED_TARGETS.json',expected);save(out/'BINDING_LINEAGE.json',dict(qualification=pin(qualified),i3Manifest=pin(base/'new-files.json'),permanentPayloadCount=7,readyForInstall=False,combinedProjectionPending=True))
 print(json.dumps(dict(manifest=pin(out/'new-files.json'),expectedTargets=pin(out/'EXPECTED_TARGETS.json'))))
def main():
 ap=argparse.ArgumentParser();sp=ap.add_subparsers(dest='action',required=True)
 q=sp.add_parser('qualify');q.add_argument('--repo',required=True);q.add_argument('--game',required=True);q.add_argument('--original-bundle',required=True);q.add_argument('--units',required=True);q.add_argument('--source-ref',required=True);q.add_argument('--dotnet',required=True);q.add_argument('--cli-home',required=True);q.add_argument('--out',required=True)
 e=sp.add_parser('extend-i3');e.add_argument('--qualification',required=True);e.add_argument('--i3-bundle',required=True);e.add_argument('--out',required=True)
 a=ap.parse_args();recipe=read(HERE/'recipe.json');(qualify if a.action=='qualify' else extend)(a,recipe)
if __name__=='__main__':main()
