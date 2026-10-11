"""Measure an omitted tail-closure contact on the untouched original idle."""
from pathlib import Path
import bpy,ast,json,hashlib
H=Path(__file__).resolve().parent;legacy=H.parent/'lift_lower_shake_r48/render.py';nodes=[]
for n in ast.parse(legacy.read_text()).body:
    if isinstance(n,ast.For) and isinstance(n.target,ast.Name) and n.target.id=='MODE':break
    nodes.append(n)
ns={'__file__':str(legacy),'__name__':'r97_source_contact_audit'};exec(compile(ast.Module(body=nodes,type_ignores=[]),str(legacy),'exec'),ns);ns['MODE']='head_turn';rows=[]
current=json.loads((H/'head_turn_saved_checks.json').read_text())['contact_phases']
for saved in current:
    f=saved['frame'];ns['apply'](f/2);old=ns['tree'](ns['cloth']);tail=len(old.overlap(ns['tree'](bpy.data.objects['Cataphract_R13_Upper_Tail_Lamellar_Closure'])));torso=len(old.overlap(ns['tree'](bpy.data.objects['Cataphract_Varangian_Torso_R1'])))
    rows.append({'frame':f,'original_cape_tail_pairs':tail,'fitted_cape_tail_pairs':saved['cape']['Cataphract_R13_Upper_Tail_Lamellar_Closure'],'original_cape_original_torso_pairs':torso,'fitted_cape_scale_torso_pairs':saved['cape']['R97_Cataphract_R83_Full_Original_Torso']})
identical=all(r['original_cape_tail_pairs']==r['fitted_cape_tail_pairs'] for r in rows)
(H/'source_contact_comparison.json').write_text(json.dumps({'source_recipe_sha256':hashlib.sha256(legacy.read_bytes()).hexdigest(),'samples':rows,'tail_counts_identical':identical,'maximum_original_tail_pairs':max(r['original_cape_tail_pairs'] for r in rows),'maximum_fitted_tail_pairs':max(r['fitted_cape_tail_pairs'] for r in rows),'limits':'Actual untouched original action evaluated via its verified recipe. Nonzero tail closure/cape crossings are an unresolved source/current contact gap, not an acceptance or collision-free proof; old R46/R48 contact receipts omitted this target.'},indent=2)+'\n');print('## R97 original/fitted tail contact comparison',identical,max(r['original_cape_tail_pairs'] for r in rows),max(r['fitted_cape_tail_pairs'] for r in rows),flush=True)
