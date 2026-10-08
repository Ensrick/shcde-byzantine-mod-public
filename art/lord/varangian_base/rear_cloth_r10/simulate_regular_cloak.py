"""Run exact native R10 cloth; retain every sample, no filtering or projection."""
from pathlib import Path
import sys,json,hashlib
base=Path(__file__).parent.parent/'rear_cloth_r9/rerun_cloth.py'
code=base.read_text()
code=code.replace("assert len(pins)==46 and len(mesh.vertices)==N==1003", "assert len(pins)==profile['expected_pins'] and len(mesh.vertices)==N==1241")
code=code.replace("assert profile['variant']=='bounded_collision_response'", "assert profile['variant']=='regular_cloak_native'")
code=code.replace("cl.show_viewport=cl.show_render=True", "cl.point_cache.frame_start=1;cl.point_cache.frame_end=END\ncl.show_viewport=cl.show_render=True")
code=code.replace("Lord_Right_R9_NATIVE_SETUP.blend", "Lord_Right_R10_NATIVE_SETUP.blend")
code=code.replace("Lord_Right_R9_CLOTH_REVIEW.blend", "Lord_Right_R10_CLOTH_REVIEW.blend")
code=code.replace("OUT.mkdir(parents=True)", "OUT.mkdir(parents=True);(OUT/'recipe_effective.py').write_text(EFFECTIVE_CODE)")
code=code.replace("## R9", "## R10")
code=code.replace("Native Cloth resimulation of frozen H21 setup; bounded collision-response comparison, no raw smoothing/projection/body edits/export/install.", "Native continuous R10 garment rebuild; exact300-step solve; same body/action/materials/active collisions; zero-wind geometry control; no smoothing/projection/export/install.")
EFFECTIVE_CODE=code
exec(compile(code,str(base),'exec'),globals())
report_path=OUT/'report.json';report=json.loads(report_path.read_text())
report.update(garment_rebuild_source=str(input_scene),garment_rebuild_source_sha256=sha(input_scene),recipe_effective_sha256=hashlib.sha256(code.encode()).hexdigest(),base_runner_sha256=sha(base))
report['cloth_parameters']['mass_per_vertex']=float(cl.settings.mass)
report_path.write_text(json.dumps(report,indent=2))
