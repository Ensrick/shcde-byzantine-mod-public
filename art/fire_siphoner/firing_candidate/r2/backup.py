"""Verified local review checkpoint; do not overwrite any prior archive."""
import hashlib,json,zipfile
from pathlib import Path
from datetime import datetime
HERE=Path(__file__).resolve().parent;CASE=HERE.parents[2]/'reference_workflow/cases/fire-siphoner-step-aim-20261003'
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
r=json.loads((HERE/'receipt.json').read_text());assert sha(r['candidate'])==r['candidate_sha256']
files=[Path(r['candidate'])]+list(HERE.glob('*.py'))
files += [HERE/name for name in ('README.md','receipt.json','checks_summary.json','case_review.json','framing.json','validation.json','plume_clearance.json','source_lower_chain.json')]
files += [HERE/'review'/name for name in ('middle_front_side_quarter.gif','middle_left_rear.gif','low_cycle.gif','high_cycle.gif','aim_angles.jpg','candidate_all_phases.jpg','knee_before_after.jpg','low_phases.jpg','high_phases.jpg')]
files += [CASE/'preservation_final.json']
out=Path.home()/'Downloads'/('Byzantine_Fire_Siphoner_Firing_R2_'+datetime.now().strftime('%Y%m%d-%H%M%S')+'.zip')
assert not out.exists();members={}
with zipfile.ZipFile(out,'x',compression=zipfile.ZIP_DEFLATED,compresslevel=3) as archive:
    for path in files:
        assert path.is_file(),path
        name='fire_siphoner_firing_r2/'+(str(path.relative_to(HERE)).replace('\\','/') if path.is_relative_to(HERE) else path.name)
        members[name]=sha(path);archive.write(path,name)
    archive.writestr('fire_siphoner_firing_r2/FILES_SHA256.json',json.dumps(members,indent=2)+'\n')
with zipfile.ZipFile(out) as archive:
    assert archive.testzip() is None
    for name,value in members.items():
        assert hashlib.sha256(archive.read(name)).hexdigest()==value,name
record={'path':str(out),'zip_sha256':sha(out),'candidate_sha256':r['candidate_sha256'],'verified_members':len(members),'author_review':'pending','installed':False}
(HERE/'backup_receipt.json').write_text(json.dumps(record,indent=2)+'\n');print(json.dumps(record),flush=True)
