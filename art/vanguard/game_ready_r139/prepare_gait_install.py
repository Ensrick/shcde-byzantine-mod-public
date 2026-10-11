"""Prepare only a committed, reviewed two-file gait QA bundle. No live write.

Full Vanguard appearance/ammunition requirements remain open. This bundle
cannot include art, stats, supply activation, shared configs, or other plugins.
"""
import argparse, hashlib, json, shutil, subprocess
from pathlib import Path

H=Path(__file__).resolve().parent;R=H.parents[2]
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
read=lambda p:json.loads(Path(p).read_text(encoding='utf-8-sig'))
ap=argparse.ArgumentParser();ap.add_argument('--candidate',type=Path,required=True);ap.add_argument('--game',type=Path,required=True)
a=ap.parse_args();out=a.candidate.resolve();build=read(out/'build.json');dll=out/'ByzantineUnits.dll'
assert build['version']=='0.1.67' and sha(dll)==build['candidateSHA256']
assert sha(out/'info.json')==build['infoSHA256']
subprocess.run(['git','cat-file','-e',build['sourceCommit']+'^{commit}'],cwd=R,check=True)
scope=read(out/'scope.json');assert scope['passed'] and scope['preservedMethods']==887 and scope['changedMethods']==2 and scope['nativeWrites'] is False
for name in ('gait_green.json','motion_reader.json'):
 proof=read(out/name);assert proof['passed'];assert proof.get('source',proof.get('candidateSHA256'))==build['candidateSHA256']
assert read(out/'baseline_red.json')['failures']==8960
assert read(out/'scope_negative/receipt.json')['passed']
abi=read(out/'whole_candidate_abi.json');assert abi['Summary']['Broken']==abi['Summary']['Errors']==0
assert any(p['Sha256'].lower()==build['candidateSHA256'] for p in abi['Plugins'])
deps=read(out/'dependencies.json');assert deps['passed']
review=(H/'evidence/gait_independent_review.md').read_text(encoding='utf8')
assert build['candidateSHA256'] in review and 'gait-only' in review,'Exact candidate needs independent review addendum'
plugin=a.game/'BepInEx/plugins/ByzantineUnits';assert sha(plugin/'ByzantineUnits.dll')==build['failedBaseline'],'Baseline advanced: preserve/rebase'
bundle=out/'install_bundle';bundle.mkdir(exist_ok=False)
rows=[]
for name in ('ByzantineUnits.dll','info.json'):
 target=plugin/name;shutil.copy2(out/name,bundle/name)
 rows.append({'target':target.relative_to(a.game).as_posix(),'source':name,'sha256':sha(bundle/name),
              'replaces':sha(target),'sourceCommit':build['sourceCommit'],'version':'0.1.67'})
(bundle/'new-files.json').write_text(json.dumps(rows,indent=2)+'\n',encoding='utf8')
receipt={'state':'PREPARED gait-only author QA bundle; no installation or full-unit approval',
 'sourceCommit':build['sourceCommit'],'candidateSHA256':build['candidateSHA256'],'changedFiles':2,
 'independentReviewSHA256':sha(H/'evidence/gait_independent_review.md'),
 'nativeWrite':False,'protected':'All art, other compiled methods, other plugins/configs, bow/hurt/dialogue sound state.',
 'remaining':'Author walk/faster-setting review, final hook/camera output; full incident ammo/appearance/team/shield/Arsenal requirements.'}
(out/'gait_install_gate.json').write_text(json.dumps(receipt,indent=2)+'\n',encoding='utf8')
print('Prepared exact two-file gait-only QA bundle, NOT installed')
