"""Render the explicitly failed candidate to locate defects; no approval gate bypass.

This separate diagnostic output is labeled failed in its receipt. It is not the
finished-motion renderer and cannot be mistaken for its verified output folder.
"""
from pathlib import Path
F=Path(__file__).resolve();p=F.with_name('render.py');code=p.read_text()
old="meta=json.loads((ROOT/'manifest.json').read_text());assert sha(bpy.data.filepath)==meta['candidate_sha256']"
new="""meta=json.loads((ROOT/'refined_motion_report.json').read_text());assert sha(bpy.data.filepath)==meta['candidate_sha256']
failedAudit=json.loads((ROOT/'refined_motion_verification.json').read_text())
assert failedAudit['scene_sha256']==meta['candidate_sha256'] and not failedAudit['passed_measured_subset']
assert json.loads((ROOT/'upper_arm_audit.json').read_text())['scene_sha256']==meta['candidate_sha256']"""
assert code.count(old)==1;code=code.replace(old,new)
code=code.replace('timesteps=list(range(45))','timesteps=list(range(89))')
code=code.replace("frames=ROOT/('stills' if MODE=='stills' else 'frames')","frames=ROOT/'diagnostic_frames'")
code=code.replace("('stills_receipt.json' if MODE=='stills' else 'render_receipt.json')","'diagnostic_render_receipt.json'")
code=code.replace("'scope':'actual equipped Cycles renders, original source materials with shared team tint; no painted pose correction'","'scope':'FAILED CANDIDATE DIAGNOSTIC; elbow transition and upper-arm armor fit unresolved; downstroke only, no recovery or author approval','known_failures':failedAudit['failures'],'actual_materials':'original source materials with shared team tint; no painted pose correction'")
exec(compile(code,str(p),'exec'))
