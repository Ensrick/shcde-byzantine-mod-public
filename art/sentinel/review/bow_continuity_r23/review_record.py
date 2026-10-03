"""Record latest author feedback without broadening approval scope."""
import json,hashlib
from pathlib import Path
HERE=Path(__file__).resolve().parent
def feedback():
    path=HERE.parents[1]/'CURRENT_REVIEW.json';d=json.loads(path.read_text())
    d['latest_motion_feedback']={'date':'2026-10-03','review':'review/stance_draw_r22','author_quote':"The bows motion doesn't look smooth. We have new research on animation that may be of use. Review that and follow it.",'status':'revision_requested','replacement_work':'review/bow_continuity_r23','scope':'Smooth full-shot bow and dependent body/arm/prop timing; no new appearance rejection or approval inferred.'}
    for r in d['motion_reviews']:
        if r['review']=='review/stance_draw_r22':r['status']='author_requested_smoothness_revision';r['replacement']='review/bow_continuity_r23'
    path.write_text(json.dumps(d,indent=2)+'\n')
if __name__=='__main__':feedback()
