"""Fixed cameras, actual saved analytic segment. No endpoint re-fitting."""
from pathlib import Path
F=Path(__file__).resolve();p=F.with_name('render.py');code=p.read_text()
old="meta=json.loads((ROOT/'manifest.json').read_text());assert sha(bpy.data.filepath)==meta['candidate_sha256']"
new="""meta=json.loads((ROOT/'analytic_motion_report.json').read_text());assert meta['downstroke_samples_complete'];assert sha(bpy.data.filepath)==meta['candidate_sha256']
verificationPath=ROOT/'analytic_motion_verification.json'
verification=json.loads(verificationPath.read_text()) if verificationPath.exists() else {}
verified=verification.get('scene_sha256')==meta['candidate_sha256'] and verification.get('passed_measured_subset') is True
if MODE!='stills':assert verified,'Motion review gate: matching saved between-frame audit must pass; failed stills are diagnostic only'"""
assert code.count(old)==1;code=code.replace(old,new)
code=code.replace("frames=ROOT/('stills' if MODE=='stills' else 'frames')","frames=ROOT/('analytic_motion_stills' if MODE=='stills' else 'analytic_motion_frames')")
code=code.replace("('stills_receipt.json' if MODE=='stills' else 'render_receipt.json')","('analytic_motion_stills_receipt.json' if MODE=='stills' else 'analytic_motion_render_receipt.json')")
exec(compile(code,str(p),'exec'))
