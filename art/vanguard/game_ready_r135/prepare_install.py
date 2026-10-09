"""Bundle only verified owned changes for the existing guarded shared installer."""
import argparse, hashlib, json, shutil, subprocess
from pathlib import Path

H=Path(__file__).resolve().parent;R=H.parents[2]
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest().upper()
read=lambda p:json.loads(Path(p).read_text(encoding='utf-8-sig'))
ap=argparse.ArgumentParser();ap.add_argument('--plan',type=Path,required=True);a=ap.parse_args()
p=read(a.plan);O=Path(p['output']);game=Path(p['game']);plugin=Path(p['plugin']);b=read(O/'build.json')
assert sha(plugin/'ByzantineUnits.dll')==p['baseline_dll_sha256'].upper(),'live runtime changed; rebase first'
assert sha(plugin/'units/Vanguard/body_skirmisher/manifest.json')==p['baseline_atlas_sha256'].upper(),'live Vanguard changed'
assert sha(b['dll'])==b['dllSha256'].upper() and sha(b['info'])==b['infoSha256'].upper()
assert not read(O/'compiled_scope_corrected.json')['unexpectedDifferences'], 'compiled scope check failed'
assert (O/'review/INSPECTED.json').exists(), 'visual review required'
assert read(O/'review/INSPECTED.json')['approvedForInstall']
assert len(read(O/'pack_audit.json'))==9
bundle=O/'install_bundle';bundle.mkdir(exist_ok=False)
commit=subprocess.check_output(['git','-C',str(R),'rev-parse','HEAD'],text=True).strip()
rows=[]
files=[(f,f.relative_to(O/'package').as_posix(),commit) for f in (O/'package').rglob('*') if f.is_file()]
files += [(Path(b['dll']),'ByzantineUnits.dll',b['sourceCommit']),(Path(b['info']),'info.json',b['sourceCommit'])]
for src,rel,source in files:
    assert rel.startswith(('units/Vanguard/','assets/menu_vanguard.png')) or rel in ('ByzantineUnits.dll','info.json'),rel
    target=plugin/rel;digest=sha(src)
    if target.exists() and sha(target)==digest:continue
    dest=bundle/rel;dest.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(src,dest);assert sha(dest)==digest
    row={'target':target.relative_to(game).as_posix(),'source':rel,'sha256':digest,'sourceCommit':source,'version':b['version']}
    if target.exists():row['replaces']=sha(target)
    rows.append(row)
assert len({r['target'] for r in rows})==len(rows)
(bundle/'new-files.json').write_text(json.dumps(rows,indent=2)+'\n',encoding='utf-8')
(O/'bundle.json').write_text(json.dumps({'bundle':str(bundle),'changedFiles':len(rows),'bytes':sum((bundle/r['source']).stat().st_size for r in rows),'build':b,'artCommit':commit},indent=2)+'\n',encoding='utf-8')
print('Prepared',len(rows),'owned changed files for guarded install; no game writes',flush=True)
