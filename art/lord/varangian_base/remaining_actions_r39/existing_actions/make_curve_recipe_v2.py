"""Retain failed V1; bound inner solve and checkpoint best whole-curve iterates."""
import ast
import hashlib
import json
from pathlib import Path

OWN = Path(__file__).resolve().parent
SOURCE = OWN / 'plan_attack_curve.py'
EXPECTED = 'df5d3a676e1dc2041bd9860b4a28347c814a11524a726032b256a191ac3e2f77'
assert hashlib.sha256(SOURCE.read_bytes()).hexdigest() == EXPECTED
text = SOURCE.read_text()


def replace(old, new):
    global text
    assert text.count(old) == 1, old
    text = text.replace(old, new)


replace("'existing_actions/reachable_'+ACTION+'_v1'", "'existing_actions/reachable_'+ACTION+'_v2'")
replace("sparsity=sparsity.tocsr();calls=0;started=time.monotonic()",
        "sparsity=sparsity.tocsr();calls=0;started=time.monotonic();best_cost=float('inf');best_coefficients=None")
replace(' global calls\n', ' global calls,best_cost,best_coefficients\n')
replace(" out.extend((3*np.diff(c,n=2,axis=0)).reshape(-1));calls+=1\n if calls%150==0:print('GLOBAL',calls,'seconds',round(time.monotonic()-started,1),'cost',round(float(np.dot(out,out)),3),flush=True)",
        " out.extend((3*np.diff(c,n=2,axis=0)).reshape(-1));calls+=1\n"
        " cost=float(np.dot(out,out))\n"
        " if np.isfinite(cost) and cost<best_cost:best_cost=cost;best_coefficients=c.copy()\n"
        " if calls%150==0:\n"
        "  snapshot=dict(status='UNQUALIFIED numeric iterate only; not a native action or accepted curve',function_calls=calls,elapsed_seconds=time.monotonic()-started,cost=best_cost,coefficient_controls=best_coefficients.tolist(),sample_count=N,source_action_sha256=meta['sha256'],limits_unchanged=True)\n"
        "  temporary=OWN/'ITERATE.tmp';temporary.write_text(json.dumps(snapshot,indent=2)+'\\n',encoding='utf-8');temporary.replace(OWN/'ITERATE.json')\n"
        "  print('GLOBAL',calls,'seconds',round(time.monotonic()-started,1),'cost',round(cost,3),flush=True)")
replace('jac_sparsity=sparsity,max_nfev=90,ftol=',
        "jac_sparsity=sparsity,tr_options={'maxiter':60},max_nfev=45,ftol=")
replace("action=ACTION, inherited_v6_recipe_sha256=",
        "action=ACTION, derivative_v2_changes='45 outer evaluations,60 inner LSMR iterations, periodic best complete-curve coefficient checkpoints; native bounds/targets/weights unchanged', inherited_v6_recipe_sha256=")
ast.parse(text)
output = OWN / 'plan_attack_curve_v2.py'
assert not output.exists()
output.write_text(text, encoding='utf-8')
(OWN / 'CURVE_DERIVATION_V2.json').write_text(json.dumps(dict(
    original_recipe=str(SOURCE), original_recipe_sha256=EXPECTED,
    derivative_recipe=str(output), derivative_recipe_sha256=hashlib.sha256(output.read_bytes()).hexdigest(),
    failure='V1 sweep sparse trust-region solve reached exact600s worker bound before final curve output; original targets and failed worker traces retained',
    changes=['Limit outer trust-region evaluations45 rather than90',
             'Bound inner LSMR iterations60',
             'Persist complete best coefficient iterate every150 residual calls; explicitly unqualified',
             'Fresh namedV2 result directory; old failedV1 artifacts retained'],
    preserved='Original source body, same coherent target transform and actual mace slide, same model controls/native bounds, same residual weights and exact carry entry/end'), indent=2) + '\n', encoding='utf-8')
print(str(output))
