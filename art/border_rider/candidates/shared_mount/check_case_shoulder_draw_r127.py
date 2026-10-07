"""Fresh cased bow surface audit for complete R127, original R122 coverage."""
import sys,json,shutil
from pathlib import Path
H=Path(__file__).resolve().parent;sys.path.insert(0,str(H))
import check_bow_case_r122 as check
REVIEW=check.R/'art/border_rider/review/shoulder_draw_r127'

def main():
    # The original R122 checker expects only bow-case receipt schemas. The
    # full-action build receipt also has "candidate" but deliberately no "id".
    # Isolate the actual equipment receipt, without editing/skipping its checks.
    check.OUT=REVIEW/'_work/case-audit'
    check.OUT.mkdir(parents=True,exist_ok=True)
    source=REVIEW/'shoulder_draw_r127_receipt.json'
    rec=json.loads(source.read_text())
    assert rec['id']=='shoulder_draw_r127' and rec['samples']==75
    shutil.copyfile(source,check.OUT/source.name)
    assert [p.name for p in check.OUT.glob('*_receipt.json')]==[source.name]
    check.main()
    result=check.OUT/'shoulder_draw_r127_contacts.json'
    contacts=json.loads(result.read_text())
    assert contacts['tested_frames']==rec['end']-rec['start']+1==76
    assert contacts['tested_new_parts'] and contacts['tested_visible_targets']
    assert not contacts['maximum_crossing_triangle_pairs'],contacts['maximum_crossing_triangle_pairs']
    shutil.copyfile(result,REVIEW/result.name)

if __name__=='__main__':main()
