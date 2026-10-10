"""Bundle verified current-baseline runtime and18-bank art for guarded transaction."""
import argparse,hashlib,json,shutil,subprocess
from pathlib import Path
H=Path(__file__).resolve().parent;R=H.parents[2]
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest().upper()
read=lambda p:json.loads(Path(p).read_text(encoding='utf-8-sig'))
ap=argparse.ArgumentParser();ap.add_argument('--plan',type=Path,required=True);a=ap.parse_args()
p=read(a.plan);O=Path(p['output']);game=Path(p['game']);plugin=Path(p['plugin']);b=read(O/'build.json')
assert sha(plugin/'ByzantineUnits.dll')==p['baseline_dll_sha256'].upper(),'Actual shared runtime advanced: rebase'
assert sha(plugin/'units/Vanguard/body_skirmisher/manifest.json')==p['baseline_atlas_sha256'].upper(),'Actual Vanguard art advanced'
assert sha(b['dll'])==b['dllSha256'].upper() and sha(b['info'])==b['infoSha256'].upper()
assert read(O/'package_verification.json')['passed'] and len(read(O/'package_verification.json')['banks'])==18
assert read(O/'review/INSPECTED.json')['approvedForInstall'],'Actual visual self-review required'
assert read(O/'compiled_scope.json')['unexpectedDifferences']==[]
assert read(O/'dependencies.json')['passed']
assert read(O/'native_abi.json')['Summary']['Errors']==0
assert read(O/'native_abi.json')['Summary']['Broken']==0
assert read(O/'sound_preservation.json')['passed']
assert len(read(O/'pack_audit.json'))==len(read(O/'triangle_pack_audit.json'))==9
bundle=O/'install_bundle';bundle.mkdir(exist_ok=False);rows=[]
commit=subprocess.check_output(['git','rev-parse','HEAD'],cwd=R,text=True).strip()
files=[(f,f.relative_to(O/'package').as_posix(),commit) for f in (O/'package').rglob('*') if f.is_file()]
files +=[(Path(b['dll']),'ByzantineUnits.dll',b['sourceCommit']),(Path(b['info']),'info.json',b['sourceCommit'])]
for src,rel,source in files:
 assert rel.startswith(('units/Vanguard/','assets/menu_vanguard.png')) or rel in ['ByzantineUnits.dll','info.json']
 target=plugin/rel;digest=sha(src)
 if target.exists() and sha(target)==digest:continue
 dest=bundle/rel;dest.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(src,dest);assert sha(dest)==digest
 row={'target':target.relative_to(game).as_posix(),'source':rel,'sha256':digest,'sourceCommit':source,'version':b['version']}
 if target.exists():row['replaces']=sha(target)
 rows.append(row)
assert len({r['target'] for r in rows})==len(rows)
(bundle/'new-files.json').write_text(json.dumps(rows,indent=2)+'\n')
(O/'bundle.json').write_text(json.dumps({'bundle':str(bundle),'changedFiles':len(rows),'bytes':sum((bundle/r['source']).stat().st_size for r in rows),'build':b,'artCommit':commit},indent=2)+'\n')
print('Prepared',len(rows),'owned changed files for guarded install. NO GAME WRITE.')
