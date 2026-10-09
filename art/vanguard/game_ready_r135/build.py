"""Compile only a committed appearance delta over hash-frozen actual installed sources."""
import argparse,hashlib,json,shutil,subprocess,tarfile,time
from pathlib import Path
H=Path(__file__).resolve().parent;R=H.parents[2]
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
read=lambda p:json.loads(Path(p).read_text(encoding='utf-8-sig'))
ap=argparse.ArgumentParser();ap.add_argument('--plan',type=Path,required=True);ap.add_argument('--commit',required=True);ap.add_argument('--version',default='0.1.65');a=ap.parse_args();plan=read(a.plan);O=Path(plan['output']);commit=subprocess.check_output(['git','rev-parse',a.commit],cwd=R,text=True).strip()
B=O/('build_'+commit[:10]);B.mkdir(exist_ok=False);archive=B/'source.tar'
subprocess.run(['git','-c','core.autocrlf=false','archive','--format=tar','-o',str(archive),commit,'--','art/vanguard/game_ready_r135'],cwd=R,check=True)
with tarfile.open(archive) as tar:tar.extractall(B/'committed',filter='data')
delta=B/'committed/art/vanguard/game_ready_r135';src=B/'src';shutil.copytree(delta/'baseline_source',src)
inv=read(delta/'baseline_source_inventory.json')
for rel,digest in inv.items():
 p=src/rel
 if sha(p)!=digest:
  assert p.read_bytes().replace(b'\r\n',b'\n')==(O/'baseline_source'/rel).read_bytes().replace(b'\r\n',b'\n'),('source changed',rel)
units=src/'runtime/units'
for p in (delta/'src').glob('*.cs'):shutil.copy2(p,units/'src'/p.name)
for rel in ['src/UnitsPlugin.cs','ByzantineUnits.csproj','info.json']:
 p=units/rel;s=p.read_text(encoding='utf-8-sig');assert plan['baseline_version'] in s;p.write_text(s.replace(plan['baseline_version'],a.version),encoding='utf-8')
changed=[]
for rel in inv:
 old=(O/'baseline_source'/rel).read_bytes().replace(b'\r\n',b'\n');new=(src/rel).read_bytes().replace(b'\r\n',b'\n')
 if new!=old:changed.append(rel)
assert set(changed)=={'runtime/units/src/UnitSprites.cs','runtime/units/src/UnitPlacement.cs','runtime/units/src/UnitsPlugin.cs','runtime/units/ByzantineUnits.csproj','runtime/units/info.json'},changed
G=Path(plan['game']);P=Path(plan['plugin']);assert sha(P/'ByzantineUnits.dll')==plan['baseline_dll_sha256']
with (B/'build.log').open('w') as log:
 r=subprocess.run(['dotnet','build',str(units/'ByzantineUnits.csproj'),'-c','Release','-nologo','-v','q','-p:GameDir='+str(G),'-p:SourceRevisionId='+commit,'-p:ContinuousIntegrationBuild=true','-p:PathMap='+str(B)+'=/_/'],stdout=log,stderr=subprocess.STDOUT)
assert r.returncode==0,(B/'build.log').read_text(encoding='utf-8',errors='replace')[-6000:]
dll=units/'bin/Release/net481/ByzantineUnits.dll';result={'version':a.version,'sourceCommit':commit,'baselineDllSha256':plan['baseline_dll_sha256'],'source':str(src),'dll':str(dll),'info':str(units/'info.json'),'dllSha256':sha(dll),'infoSha256':sha(units/'info.json'),'changed_baseline_files':changed,'new_source':'VanguardShieldState.cs','other_baseline_sources_unchanged':True}
(O/'build.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8');print('R135 BUILT',a.version,sha(dll),flush=True)
