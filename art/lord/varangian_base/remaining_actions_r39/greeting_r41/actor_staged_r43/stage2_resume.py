"""New owned job continuing exact completed witnesses; failed job stays failed."""
from pathlib import Path
import json,sys
OWN=Path(__file__).resolve().parent;sys.path.insert(0,str(OWN))
import capture_resume
from capture_resume import sha,verify
def adapted_source():
    source=OWN/'stage2.py';text=source.read_text()
    old='from capture_contact_v7 import capture';assert text.count(old)==1;text=text.replace(old,'from capture_resume import capture')
    old='from common import *';assert text.count(old)==1;text=text.replace(old,old+'\nfrom capture_resume import sha,verify')
    old="native_pose_keys='Actual saved native owned LINEAR greeting channels; fresh full565 verification; no reused failed prefix'";assert text.count(old)==1;text=text.replace(old,"native_pose_keys='Actual saved native owned LINEAR greeting channels;565 fresh geometry/guard samples with explicitly bound completed physical witness prefix'")
    old="'geometry/CAPTURE.json')";assert text.count(old)==1;text=text.replace(old,"'geometry/CAPTURE.json','geometry/PREFIX_PARITY.json','geometry/CALLBACK_COMPLETE_PREFIX.json','PREFIX_RESUME_PROOF.json')")
    old='failed_prefix_reuse=0';assert text.count(old)==1;text=text.replace(old,"failed_prefix_reuse=_resume['reused_completed_critical_witnesses'],prefix_resume=_resume,proof=dict(path=str(out/'PREFIX_RESUME_PROOF.json'),sha256=sha(out/'PREFIX_RESUME_PROOF.json'))")
    old='fresh_critical_keyed_samples=565';assert text.count(old)==1;text=text.replace(old,"fresh_critical_keyed_samples=_resume['fresh_critical_callbacks'],fresh_geometry_keyed_samples=565,fresh_nonphysical_guard_samples=565")
    old='exact same saved actor receives full565 fresh critical/guard sampling and final complete model/action signature equality in stage2.';assert text.count(old)==1;text=text.replace(old,'exact same saved actor receives565 fresh geometry and nonphysical guard samples; bound completed physical witnesses are reused only after exact native parity, and remaining physical callbacks run fresh. Final complete model/action signature equality is mandatory.')
    old="write(out/'POINT_EXTRACTION_READBACK.json',critical.intersection_points.diagnostics)";assert text.count(old)==1;text=text.replace(old,"write(out/'POINT_EXTRACTION_READBACK.json',dict(critical.intersection_points.diagnostics,diagnostic_scope='Current critical constructor calibration plus freshly evaluated suffix only; reused physical prefix statistics are not reconstructed.',reused_physical_rows=_resume['reused_completed_critical_witnesses'],fresh_physical_rows=_resume['fresh_critical_callbacks']))")
    old="write(out/'ACTOR.json',final)";assert text.count(old)==1
    text=text.replace(old,"final['authorities'].update(_resume_authorities)\n    "+old)
    return text
def main():
    freeze=Path(sys.argv[-1]);spec=json.loads(freeze.read_text());verify(spec['sha256']);resume=capture_resume.configure(spec)
    text=adapted_source()
    exec(compile(text,str(Path(__file__)),'exec'),dict(__file__=str(Path(__file__)),__name__='__main__',_resume=resume,_resume_authorities=dict(capture_resume.MANIFEST['authorities'],**{str(Path(spec['resume_manifest']['path']).resolve()):spec['resume_manifest']['sha256']})))
if __name__=='__main__':main()
