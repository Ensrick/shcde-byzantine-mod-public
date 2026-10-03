"""Read actual installed Quaternius clip names and record the author's verdict."""
import hashlib,json,struct
from pathlib import Path
HERE=Path(__file__).resolve().parent
ART=HERE.parents[2]
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
report={}
for name in ('UAL1_Standard.glb','UAL2_Standard.glb'):
    p=ART/'shared_humanoid/assets'/name
    raw=p.read_bytes();size,kind=struct.unpack_from('<II',raw,12)
    data=json.loads(raw[20:20+size])
    names=[a.get('name') for a in data.get('animations',[])]
    report[name]={'sha256':sha(p),'clips':names,'bow_matches':[n for n in names if any(s in n.lower() for s in ('bow','archer','arrow'))]}
(HERE/'quaternius_inventory.json').write_text(json.dumps(report,indent=2)+'\n')
p=ART/'sentinel/CURRENT_REVIEW.json';t=json.loads(p.read_text())
words="Doesn't quaternions have a bow animations This is terrible. Somehow the border rider has perfect archery animations but you don't for this guy"
t['request']=words;t['status']='R19_motion_rejected_existing_bow_motion_research'
t['active_review']='review/border_shot_r20'
t['last_author_verdict']={'date':'2026-10-02','candidate':t['current_candidate'],'candidate_sha256':'31985fdf93bec6cb059df7f5ed2685208e626364b11b86591878e48dade44fb2','author_words':words,'scope':'R19 shooting motion rejected; author identifies Border Rider archery as desirable source','status':'rejected_motion'}
for r in t['motion_reviews']:
    if r.get('review')=='review/posture_r19':r['status']='author_rejected_motion_despite_sampled_numeric_passes';r['replacement']='review/border_shot_r20'
t['posture_correction']['author_review']='rejected'
p.write_text(json.dumps(t,indent=2)+'\n')
source=ART/'sentinel/review/strap_r18/Sentinel_Smooth_Strap_R18.blend'
contract={'request':words,'source_scene':str(source.relative_to(ART)),'source_sha256':sha(source),'allowed':['New source-derived standing bow shot action','Dependent bow/string/arrow review transforms'],'protected':['All geometry, materials, UVs, weights, rest skeleton and prior actions','R18 strap, R17 oval quiver, current shield, helmet and body','Original finger-local poses'],'donor':'Current Border Rider R36/R38 32-phase upper-body sequence, read-only','donor_quality_scope':'Author explicitly favors Border Rider archery; existing procedural work is not a human-authored Quaternius clip or a general quality certificate','review':'pending','sprite_exported':False,'installed':False}
(HERE/'contract.json').write_text(json.dumps(contract,indent=2)+'\n')
print({n:{'count':len(v['clips']),'bow_matches':v['bow_matches']} for n,v in report.items()})
