from pathlib import Path
own=Path(__file__).resolve().parent
s=(own/'check_plan_v3.py').read_text(encoding='utf-8').replace('complete_plan_v3','complete_plan_v4')
s=s.replace("v2=np.load(WORK/'complete_plan_v2/PLAN.npz')","v2=np.load(WORK/'complete_plan_v3/PLAN.npz')")
s=s.replace("assert np.array_equal(p['controls'][:43],v2['controls'][:43])","assert np.array_equal(p['controls'][43:],v2['controls'][43:])")
s=s.replace("assert error<2e-5;maxclosure=max(maxclosure,error)","assert error<2e-6;maxclosure=max(maxclosure,error)")
s=s.replace("prefix_held_grip_unchanged_samples=43","held_prefix_objective_tightened_samples=43,released_continuation_unchanged_samples=282")
(own/'check_plan_v4.py').write_text(s,encoding='utf-8')
s=(own/'prove_batch_v2.py').read_text(encoding='utf-8').replace('from death_batch_v2 import DeathBatch,fit_batch,smooth','from death_batch_v2 import smooth\nfrom death_batch_v4 import DeathBatchV4 as DeathBatch,fit_batch')
s=s.replace("50000*(l[:3,3]-expected[:3,3]),5000*(norm(l)-norm(expected)).ravel()","100000*(l[:3,3]-expected[:3,3]),30000*(norm(l)-norm(expected)).ravel()")
s=s.replace("BATCH_RESIDUAL_PROOF_V2.json","BATCH_RESIDUAL_PROOF_V4.json").replace("sha(OWN/'death_batch_v2.py')","sha(OWN/'death_batch_v4.py')")
(own/'prove_batch_v4.py').write_text(s,encoding='utf-8')
