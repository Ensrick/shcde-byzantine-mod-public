"""Fail-closed exact candidate preflight; never write into the game.

--env affects assembly binding, NOT the default analyzed targets. Explicitly
substitute the candidate among every current target and require its actual hash.
Use a checked subprocess for every prerequisite; any failure stops this runner.
"""
import argparse, hashlib, json, subprocess, sys
from pathlib import Path

H=Path(__file__).resolve().parent;R=H.parents[2]
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
read=lambda p:json.loads(Path(p).read_text(encoding='utf-8-sig'))

def validate_report(report,expected_sha,expected_targets):
 assert report['Summary']['Broken']==report['Summary']['Errors']==0,'Whole ABI has broken plugins'
 assert report['Summary']['Targets']==expected_targets,'Incomplete whole-stack target coverage'
 assert sum(p['Sha256'].lower()==expected_sha for p in report['Plugins'])==1,'Exact candidate was not analyzed once'

def main():
 ap=argparse.ArgumentParser();ap.add_argument('--candidate',type=Path,required=True);ap.add_argument('--game',type=Path,required=True)
 ap.add_argument('--already-installed',action='store_true',help='Readback only; expect the candidate instead of failed baseline')
 a=ap.parse_args();out=a.candidate.resolve();game=a.game.resolve();build=read(out/'build.json');dll=out/'ByzantineUnits.dll'
 assert sha(dll)==build['candidateSHA256'] and sha(out/'info.json')==build['infoSHA256']
 expected=build['candidateSHA256'] if a.already_installed else build['failedBaseline']
 assert sha(game/'BepInEx/plugins/ByzantineUnits/ByzantineUnits.dll')==expected,'Live Units baseline advanced; preserve/rebase'
 for file in ('scope.json','gait_green.json','motion_reader.json','scope_negative/receipt.json'):
  assert read(out/file)['passed'],file+' failed'
 assert read(out/'baseline_red.json')['failures']==8960
 review=(H/'evidence/gait_independent_review.md').read_text()
 assert build['candidateSHA256'] in review,'Exact independent review missing'
 tool=R/'tools/abi/AbiCheck/bin/Release/net9.0/AbiCheck.dll'
 command=['dotnet',str(tool),'--game',str(game),'--native','--quiet']
 baseline=out/'gate_current_installed_abi.json'
 subprocess.run(command+['--json',str(baseline)],cwd=R,check=True)
 before=read(baseline);assert before['Summary']['Broken']==before['Summary']['Errors']==0
 actual=game/'BepInEx/plugins/ByzantineUnits/ByzantineUnits.dll'
 targets=[]
 for p in before['Plugins']:
  path=Path(p['Path']);path=path if path.is_absolute() else game/path
  targets.append(dll if path.resolve()==actual.resolve() else path)
 assert len(targets)==before['Summary']['Targets'] and targets.count(dll)==1
 report=out/'gate_whole_exact_candidate_abi.json'
 args=command+['--env',str(dll),'--json',str(report)]
 for path in targets:args+=['--plugin',str(path)]
 subprocess.run(args,cwd=R,check=True)
 validate_report(read(report),build['candidateSHA256'],len(targets))
 deps=out/'gate_dependencies.json'
 subprocess.run(['pwsh','-NoProfile','-File',str(R/'runtime/icon-bearer/checks/check_dependency_stack.ps1'),
  '-GamePath',str(game),'-OutputPath',str(deps),'-PackageCache','C:/CodexArtWork/ib-cheer-dependencies-20261008'],cwd=R,check=True)
 assert read(deps)['passed']
 snapshot=read(Path('C:/CodexArtWork/vanguard-r139-audit-20261011/snapshot.json'))
 rows=[r for r in snapshot['files'] if r['path'].startswith('BepInEx/plugins/ByzantineUnits/') and not r['path'].endswith(('ByzantineUnits.dll','info.json'))]
 for row in rows:assert sha(game/row['path'])==row['sha256'],('Vanguard asset advanced',row['path'])
 withdrawn=[p for p in (game/'BepInEx/plugins').rglob('*.dat') if p.name in ('ArmorOrders.dat','SpearImpacts.dat','SwordImpacts.dat')]
 assert not withdrawn,'Withdrawn audio banks restored'
 record={'passed':True,'mode':'installed readback' if a.already_installed else 'preinstall',
  'candidateSHA256':build['candidateSHA256'],'wholeABI':read(report)['Summary'],
  'exactCandidateTargetCoverage':True,'vanguardAssetsUnchanged':len(rows),
  'dependencyReceiptSHA256':sha(deps),'scopeReceiptSHA256':sha(out/'scope.json'),
  'gameWrites':False,'authorAcceptance':'pending; full incident remains open'}
 (out/'gate_result.json').write_text(json.dumps(record,indent=2)+'\n')
 print('PASS: exact candidate, complete current stack, source/asset preservation; NO installation or author acceptance')

if __name__=='__main__':main()
