"""Scoped exact rigid-surface check derived from frozen overhead diagnosis."""
import ast,hashlib,json
from pathlib import Path
OWN=Path(__file__).resolve().parent
SOURCE=OWN.parent/'mapping_review/check_actual_rigid_v7.py'
EXPECTED='4c170463b91979f92006e5eda4baf8b46ddf07b97610b70ce029d4b3694f251c'
assert hashlib.sha256(SOURCE.read_bytes()).hexdigest()==EXPECTED
text=SOURCE.read_text()
def replace(old,new):
 global text
 assert text.count(old)==1,old
 text=text.replace(old,new)
replace('from pathlib import Path\n','from pathlib import Path\nimport argparse,os\nos.environ["OPENBLAS_NUM_THREADS"]="1"\nos.environ["OMP_NUM_THREADS"]="1"\n')
replace('from strict_surface_contacts import contacts,regression',"sys.path.insert(0,'C:/Users/danjo/source/repos/shcde-byzantine-mod/art/lord/varangian_base/remaining_actions_r39/mapping_review')\nfrom strict_surface_contacts import contacts,regression")
replace("OWN=WORK/'mapping_review/reachable_overhead_v7'","parser=argparse.ArgumentParser();parser.add_argument('--action',choices=['sweep','right_diagonal'],required=True);args=parser.parse_args();ACTION=args.action\nOWN=WORK/('existing_actions/reachable_'+ACTION+'_grip_v1')")
replace("sm=WORK/'existing_actions/samples_v2/overhead.json'","sm=WORK/('existing_actions/samples_v2/'+ACTION+'.json')")
replace("len(p['rows'])==181 and len(s['phases'])==181","len(p['rows'])==m['sample_count'] and len(s['phases'])==m['sample_count']")
replace("samples=181,","samples=len(rows),action=ACTION,")
replace("kernel_sha256=sha(Path(__file__).with_name('strict_surface_contacts.py'))","kernel_sha256=sha(Path(__import__('strict_surface_contacts').__file__))")
replace("'COMPLETE',out,'bad',bad,'seconds'","'COMPLETE',out,'bad',bad,'seconds'") if False else None
text=text.replace('Complete181 source half-phases','Complete source half-phases')
ast.parse(text)
out=OWN/'check_rigid.py';assert not out.exists();out.write_text(text,encoding='utf-8')
(OWN/'RIGID_DERIVATION.json').write_text(json.dumps(dict(original_recipe=str(SOURCE),original_recipe_sha256=EXPECTED,derived_recipe=str(out),derived_recipe_sha256=hashlib.sha256(out.read_bytes()).hexdigest(),changes=['Source/action routing and variable complete phase count','Fixed repo kernel path so a copied frozen script remains resolvable','Scoped numerical thread count'],unchanged='Actual current raw mace, exact transported8Head-parent helmet surfaces and solidified spine03 neckguard, same noncoplanar triangle kernel/regression. No actual skinned/native/containment/continuous/pixel approval.'),indent=2)+'\n',encoding='utf-8')
print(str(out))
