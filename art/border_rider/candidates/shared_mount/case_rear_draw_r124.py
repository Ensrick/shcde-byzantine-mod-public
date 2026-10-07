"""R124 reuses the R122 horse-only bow case on a fresh complete cape action."""
import sys,json
from pathlib import Path
H=Path(__file__).resolve().parent;sys.path.insert(0,str(H))
import bow_case_r122 as case
case.OUT=case.R/'art/border_rider/review/rear_draw_r124';case.WORK=case.OUT/'_work'
def main():
    source_folder=case.R/'art/border_rider/review/cape_rear_draw_r124'
    p=source_folder/'rear_loop_receipt.json';r=json.loads(p.read_text())
    source=Path(r['candidate']);source=source if source.is_absolute() else case.R/source
    assert case.sha(source)==r['candidate_sha256']
    inputs=[dict(id='rear_draw_r124',source=source.relative_to(case.R).as_posix(),sha256=r['candidate_sha256'],
        receipt=p.relative_to(case.R).as_posix(),start=r['start'],end=r['end'],samples=r['cycle_samples'],one_shot=False)]
    (case.OUT/'inputs.json').write_text(json.dumps(inputs,indent=2))
    case.main()
if __name__=='__main__':main()
