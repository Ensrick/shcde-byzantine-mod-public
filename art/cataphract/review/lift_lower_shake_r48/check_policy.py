"""Check rare-event counts, cooldown, one signed burst, clocks and saved state."""
import json
from pathlib import Path
from idle_selector import IdleSelector
import timing
H=Path(__file__).resolve().parent
min_gap=1000
for seed in range(240):
    s=IdleSelector(seed);seq=[s.next() for _ in range(800)]
    for start in range(0,800,8):
        assert seq[start:start+8].count('head_shake')==1
    positions=[i for i,k in enumerate(seq) if k=='head_shake']
    gaps=[b-a for a,b in zip(positions,positions[1:])]
    min_gap=min(min_gap,min(gaps));assert min(gaps)>=5
    s=IdleSelector(seed)
    for _ in range(13):s.next()
    restored=IdleSelector.restore(json.loads(json.dumps(s.state())))
    assert [s.next() for _ in range(80)]==[restored.next() for _ in range(80)]

curve=[timing.shake_amount(p/20) for p in range(73)]
assert max(curve)==1 and curve.index(max(curve))==18
assert min(curve)==-.9 and curve.index(min(curve))==23
assert abs(curve[28]-.3)<1e-10
for a,b,sign in [(0,18,1),(18,23,-1),(23,28,1),(28,72,-1)]:
    assert all(sign*(curve[i+1]-curve[i])>=-1e-10 for i in range(a,b))
assert all(curve[i]==0 for i in list(range(14))+list(range(33,73)))
lift=[timing.lift_amount(p/20) for p in range(73)]
assert max(lift)==1 and lift.index(max(lift))==17
assert min(lift)==-.65 and lift.index(min(lift))==24
assert all(lift[i]==0 for i in list(range(10))+list(range(36,73)))
assert all(lift[i]>=lift[i+1]-1e-10 for i in range(17,24))
assert abs(sum(timing.PITCH_WEIGHTS.values())-1)<1e-10
for kind in ['head_turn','head_shake']:
    assert timing.clocks(0,kind)==timing.clocks(3.6,kind)
    assert sum(timing.durations(kind))==3600
    for p in range(36):
        assert abs(timing.clocks(p/20,kind)[1]-timing.clocks((p+36)/20,kind)[1])<1e-10
out={'status':'Offline reference policy passed; runtime not installed',
     'seeds':240,'choices_checked':192000,'shake_fraction':.125,
     'minimum_choice_index_gap':min_gap,'minimum_intervening_gentle_idles':min_gap-1,
     'save_load_resume_checks':240,'one_burst_signed_extrema':[[.9,1],[1.15,-.9],[1.4,.3]],
     'burst_returns_to_neutral_seconds':1.65,'head_lift_peak_seconds':.85,'head_low_point_seconds':1.2,'pitch_returns_to_neutral_seconds':1.8,'native_horse_body_period_seconds':1.8,
     'rider_period_seconds':3.6}
(H/'policy_receipt.json').write_text(json.dumps(out,indent=2))
print(json.dumps(out,indent=2))
