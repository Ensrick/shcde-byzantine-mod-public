"""Compare protected evaluated sources, without assuming shared carry paths."""
from pathlib import Path
import hashlib,json
H=Path(__file__).resolve().parent;R=H.parents[3]
read=lambda p:json.loads(p.read_text(encoding='utf8'))
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
p=H.parent/'current_shield_lance_r103/_work/original_evaluated_signatures.json';q=H/'_work/original_evaluated_signatures.json'
a,b=read(p),read(q);assert len(a)==len(b)==201
keys=sorted(set(a[0])&set(b[0]));matches={k:sum(x[k]==y[k] for x,y in zip(a,b)) for k in keys}
out={'source_signature_files':{x.relative_to(R).as_posix():sha(x) for x in [p,q]},'phases':201,'matching_phase_counts_by_shared_object':matches,'scope':'Compare exact original R93 medium and R94 downward evaluated geometry/matrices only. Same horse does not imply same carrier or full equipped contacts. Original fingerprints include source-specific poses and existing cloth; no source modification or new motion approval.'}
(H/'source_comparison.json').write_text(json.dumps(out,indent=2)+'\n',encoding='utf8')
print('R104 native-source compare: horse skeleton equal phases',matches['AnimalArmature'],'/201; shield carrier equal phases',matches['Cataphract_Shield'],'/201.')
