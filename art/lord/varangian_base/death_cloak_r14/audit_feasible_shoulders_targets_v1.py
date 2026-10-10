"""Exact43 selected supports; all original120 input trajectories stay exact."""
from pathlib import Path
base=Path(__file__).with_name('audit_refined_targets_v1.py');code=base.read_text()
edits=[
 ("assert np.array_equal(pins,fixture['pins']) and len(pins)==120 and all(abs(w-.999)<1e-7 for w in weights.values())",
  "original_pins=fixture['pins'];gate=json.loads((root/'shoulder43_polygons_v2/preflight.json').read_text())\nassert gate['pass_fixed_polygons'] and pins==gate['pins'] and len(pins)==43 and all(w==1 for w in weights.values())"),
 ("for i in pins] for f in range(1,445)","for i in original_pins] for f in range(1,445)"),
 ("mask[pins]=False","mask[original_pins]=False"),
 ("pins=120,target_frames=444","pins=43,original_key_targets=120,target_frames=444"),
 ("actual_goal_weight=.999","actual_goal_weight=1"),
 ("Actual saved original120 targets/full444-key controller/world matrix exact.","Actual43 rigid selected supports and all original120 targets/full444-key controller/world matrix exact."),
 ("original120 targets/full444-key controller/world matrix exact.","original120 targets/full444-key controller/world matrix exact."),
 ("Refined saved original goals and physical design verified","Feasible43 supports and original full target/design data verified")]
# The unchanged-scope entry intentionally does not rewrite its historical wording.
for old,new in edits:
    assert code.count(old)==1,old;code=code.replace(old,new)
exec(compile(code,str(base),'exec'),globals())
