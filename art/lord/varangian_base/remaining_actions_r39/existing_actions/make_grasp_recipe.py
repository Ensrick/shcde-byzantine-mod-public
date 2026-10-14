"""Scoped derivative of retained overhead small-correction method, no native work."""
import ast,hashlib,json
from pathlib import Path
OWN=Path(__file__).resolve().parent
SOURCE=Path('D:/CodexArtWork/Lord_Remaining_Actions_R39/mapping_review/refine_grasp_v7.py')
EXPECTED='28c088091417791d07dada41d03c58b3b6677e8b8f8dae7292299f1de3aa173e'
assert hashlib.sha256(SOURCE.read_bytes()).hexdigest()==EXPECTED
text=SOURCE.read_text()
def replace(old,new):
 global text
 assert text.count(old)==1,old
 text=text.replace(old,new)
replace('from pathlib import Path\n','from pathlib import Path\nimport argparse,os\nos.environ["OPENBLAS_NUM_THREADS"]="1"\nos.environ["OMP_NUM_THREADS"]="1"\nos.environ["MKL_NUM_THREADS"]="1"\n')
replace("OWN=WORK/'mapping_review/reachable_overhead_v7';OWN.mkdir(exist_ok=True)","parser=argparse.ArgumentParser();parser.add_argument('--action',choices=['sweep','right_diagonal'],required=True);parser.add_argument('--global-version',type=int,choices=[2,3],required=True);args=parser.parse_args();ACTION=args.action\nOWN=WORK/('existing_actions/reachable_'+ACTION+'_grip_v1');OWN.mkdir(exist_ok=False)")
replace("planfile=WORK/'mapping_review/reachable_overhead_v6/PLAN.json'","planfile=WORK/('existing_actions/reachable_'+ACTION+'_v'+str(args.global_version)+'/PLAN.json')")
replace("source_phase=", "source_phase=") if False else None
replace("method='V6 global bounded source-led head/roll trajectory and source axial slide retained.","method='Owned action-specific global bounded source-led head/roll trajectory and source axial slide retained.")
replace("p=OWN/'PLAN.json';p.write_text", "assert len(rows)==plan['sample_count'] and all(np.isfinite(r['controls']).all() for r in rows)\np=OWN/'PLAN.json';p.write_text")
ast.parse(text)
out=OWN/'refine_grasp.py';assert not out.exists();out.write_text(text,encoding='utf-8')
(OWN/'GRASP_DERIVATION.json').write_text(json.dumps(dict(source_recipe=str(SOURCE),source_recipe_sha256=EXPECTED,derived_recipe=str(out),derived_recipe_sha256=hashlib.sha256(out.read_bytes()).hexdigest(),changes=['Only source/output routing,1thread numerical scope, full output count/finite checks','Same3degree/15mm correction bounds and source-derived slide/current-relative radial/shaft-axis grasp method','Keep exact native carry entry/end and original R26/R28 bounds'],limits='Preserves relative cup translation offsets and shaft-axis orientation; cylinder permits roll around haft. Does not assert full three-axis relative-hand-matrix identity, actual native grip, body clearance, source exact head path, pixels or author acceptance.'),indent=2)+'\n',encoding='utf-8')
print(str(out))
