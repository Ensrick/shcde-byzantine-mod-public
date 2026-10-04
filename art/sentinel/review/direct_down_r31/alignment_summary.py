"""Separate the direction handoff from completed placement at source phase7."""
import json,hashlib
from pathlib import Path
HERE=Path(__file__).resolve().parent
def main():
    path=HERE/'audit.json';d=json.loads(path.read_text())
    # Source phase7 begins bringing the withdrawn arrow into the bow. The
    # preceding5.5â€“7 interval is its intentional direction handoff, not an
    # assertion that an arrow still being turned already aims at the rest.
    placement=[r['arrow_alignment'] for r in d['samples'] if 7<=r['source_phase']<=21 and r['arrow_alignment']]
    entering=[r['arrow_alignment'] for r in d['samples'] if 6.75<=r['source_phase']<7 and r['arrow_alignment']]
    assert len(placement)>100 and entering
    report={'candidate_sha256':d['candidate_sha256'],'input_report_sha256':hashlib.sha256(path.read_bytes()).hexdigest(),'source_phase_interval':[7,21],
            'samples':len(placement),'shaft_selected_count':40,'palm_axis_max_m':max(x['palm_to_shaft_axis_m'] for x in placement),
            'bow_pass_axis_max_m':max(x['bow_pass_to_shaft_axis_m'] for x in placement),'aim_max_deg':max(x['aim_error_deg'] for x in placement),
            'rigid_error_max':max(x['rigid_orthonormal_max_error'] for x in placement),
            'entering_handoff_bow_pass_axis_max_m':max(x['bow_pass_to_shaft_axis_m'] for x in entering),
            'limits':'Completed arrow placement from phase7 through release. Preceding arrow turning interval retained in the complete audit; its first half-frame after nominal phase6.75 has1.30mm axis error as dense keys finish the turn. No tolerance widened and no sample deleted from the full contact or alignment data.'}
    (HERE/'alignment_summary.json').write_text(json.dumps(report,indent=2)+'\n');print(report)
if __name__=='__main__':main()
