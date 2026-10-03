"""Apply scoped candidate sources to the private installed-baseline snapshot and wire independent checks."""
from pathlib import Path
import hashlib,json,shutil
HERE=Path(__file__).resolve().parent;PATCH=HERE/'runtime_patch';SNAP=HERE/'out/runtime_snapshot/runtime/preview'
baseline=json.loads((HERE/'runtime_baseline.json').read_text())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest().upper()
for p in PATCH.glob('*.cs'):
 if p.name!='HopliteCombatChecks.cs':shutil.copy2(p,SNAP/'src'/p.name)
shutil.copy2(PATCH/'HopliteCombatChecks.cs',SNAP/'checks/HopliteCombatChecks.cs')
project=SNAP/'checks/PreviewChecks.csproj';code=project.read_text()
if 'HopliteCombatChecks.cs' not in code:
 code=code.replace('<Compile Include="HopliteAttackChecks.cs" />','<Compile Include="HopliteAttackChecks.cs" />\n    <Compile Include="HopliteCombatChecks.cs" />\n    <Compile Include="..\\src\\HopliteCombatSequence.cs" Link="HopliteCombatSequence.cs" />')
 project.write_text(code)
program=SNAP/'checks/Program.cs';code=program.read_text()
if 'HopliteCombatChecks.Check' not in code:
 code=code.replace('HopliteAttackChecks.Check(Report);','HopliteAttackChecks.Check(Report);\n        HopliteCombatChecks.Check(Report);')
 program.write_text(code)
protected={n:h for n,h in baseline['sources'].items() if n not in baseline['changed_existing_sources']}
assert all(sha(SNAP/'src'/n)==h for n,h in protected.items())
proof={'baseline_dll_sha256':baseline['baseline_dll_sha256'],'changed_existing_sources':baseline['changed_existing_sources'],'added_sources':['HopliteCombatSequence.cs','HopliteCombatRuntime.cs'],'protected_source_files_identical':len(protected),'candidate_sources':{p.name:sha(p) for p in sorted((SNAP/'src').glob('*.cs'))},'snapshot':str(SNAP.parent.parent)}
(HERE/'runtime_source_proof.json').write_text(json.dumps(proof,indent=2)+'\n')
print('Applied scoped patch;',len(protected),'installed sources unchanged')
