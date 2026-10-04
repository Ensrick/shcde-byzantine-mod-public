"""Check event counts, cooldown, single pulse, clocks and save/load continuity."""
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

curve=[timing.clocks(p/20,'head_shake')[2] for p in range(73)]
assert max(curve)==20 and curve.index(max(curve))==18
assert all(curve[i]<=curve[i+1]+1e-10 for i in range(18))
assert all(curve[i]>=curve[i+1]-1e-10 for i in range(18,72))
assert all(curve[i]==0 for i in list(range(14))+list(range(26,73)))
for kind in ['head_turn','head_shake']:
    assert timing.clocks(0,kind)==timing.clocks(3.6,kind)
    assert sum(timing.durations(kind))==3600
    for p in range(36):
        assert abs(timing.clocks(p/20,kind)[1]-timing.clocks((p+36)/20,kind)[1])<1e-10
out={'status':'Offline reference policy passed; runtime not installed',
     'seeds':240,'choices_checked':192000,'shake_fraction':.125,
     'minimum_choice_index_gap':min_gap,'minimum_intervening_gentle_idles':min_gap-1,
     'save_load_resume_checks':240,'single_pulse_peak_seconds':.9,
     'single_pulse_returns_to_neutral_seconds':1.3,'native_horse_body_period_seconds':1.8,
     'rider_period_seconds':3.6}
(H/'policy_receipt.json').write_text(json.dumps(out,indent=2))
print(json.dumps(out,indent=2))
