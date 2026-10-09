"""One change from shoulderV1: twelve-vertex collar self-contact exception."""
from pathlib import Path
import hashlib,json
lord_seam_base=Path(__file__).with_name('native_shoulder_supports.py')
assert hashlib.sha256(lord_seam_base.read_bytes()).hexdigest()=='f899b4924e4ae21c89f736ec75526b9d85d827df695ba7d0faf92c9c3b8fc3d0'
lord_seam_helper=Path(__file__).with_name('seam_self_contact.py')
exec(compile(lord_seam_helper.read_text(),str(lord_seam_helper),'exec'),globals())
lord_seam_edits=[('check_actual_shoulder_goals()','compare_fixture_targets()'),('c.friction=5','c.friction=5\nadd_seam_self_contact_exclusion()')]
lord_seam_code=lord_seam_base.read_text();lord_seam_marker='lord_shoulder_code=lord_shoulder_base.read_text()'
assert lord_seam_code.count(lord_seam_marker)==1
lord_seam_code=lord_seam_code.replace(lord_seam_marker,f'lord_shoulder_edits.extend({lord_seam_edits!r})\n'+lord_seam_marker)
exec(compile(lord_seam_code,str(lord_seam_base),'exec'),globals())
report.update(seam_self_contact_setup_sha256=sha(out/'seam_self_contact_setup.json'),seam_helper_sha256=sha(lord_seam_helper),
 scope=report['scope']+'Only twelve sewn-junction vertices receive a local internal-self-contact exception. All body/gear/floor collision remains; targets/rest/controller exactly equal the649-time verified120-support fixture. Full saved native cloak audits and visual review remain mandatory.')
(out/'report.json').write_text(json.dumps(report,indent=2))
