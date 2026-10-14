from pathlib import Path
own=Path(__file__).resolve().parent
s=(own/'plan_death_v3.py').read_text()
s=s.replace('from death_batch_v2 import DeathBatch,fit_batch','from death_batch_v4 import DeathBatchV4 as DeathBatch,fit_batch')
s=s.replace("out=WORK/'complete_plan_v3'","out=WORK/'complete_plan_v4'")
s=s.replace("prefix=np.load(WORK/'complete_plan_v2/PLAN.npz'","prefix=np.load(WORK/'complete_plan_v3/PLAN.npz'")
s=s.replace("sha(WORK/'complete_plan_v2/PLAN.npz')=='4590ac70a259ea6bdd1387aab3f2a49619487ad6b2f357b8297c8876ced8c967'","sha(WORK/'complete_plan_v3/PLAN.npz')=='68bde138184860b2afb3dfef3b474c22acbb4c12a69c17d20e243322ee295479'")
s=s.replace("theta=prefix['controls'][i].copy();cost=float(residual(theta)@residual(theta));reused=False","theta,cost,iterations=fit_batch(lambda values:batch.residual(values,i,seed),prefix['controls'][i],model.lo,model.hi,iterations=100);reused=False")
needle="            continuation=np.radians(2.5)\n            step_lo=np.maximum(model.lo,seed-continuation);step_hi=np.minimum(model.hi,seed+continuation)\n            theta,cost,iterations=fit_batch(lambda values:batch.residual(values,i,seed),seed,step_lo,step_hi,iterations=60)"
assert needle in s
s=s.replace(needle,"            theta=prefix['controls'][i].copy();cost=float(residual(theta)@residual(theta));reused=False")
s=s.replace("prefix_source_npz_sha256='4590ac70a259ea6bdd1387aab3f2a49619487ad6b2f357b8297c8876ced8c967'","prefix_source_npz_sha256='68bde138184860b2afb3dfef3b474c22acbb4c12a69c17d20e243322ee295479',held_objective_accuracy_margin='Only beforeleftrelease21 relativepositionweight100000/relativefullrotation30000; frozenV3released controls identical. Native2e-5matrixgate notrelaxed.'")
(own/'plan_death_v4.py').write_text(s,encoding='utf-8')
