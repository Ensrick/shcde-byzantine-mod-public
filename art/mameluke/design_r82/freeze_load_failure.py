from pathlib import Path
import shutil,json,hashlib
H=Path(__file__).resolve().parent;R=H.parents[2].parent/'shcde-byzantine-mod';F=H/'failed_library_alias';F.mkdir(exist_ok=False)
for p in [H/'transfer.py',R/'art/varangian/_scratch/logs/mam_r82_transfer.log',R/'art/varangian/_scratch/logs/mam_r82_transfer.err']:shutil.copy2(p,F/p.name)
(F/'incident.json').write_text(json.dumps(dict(stage='library name list mutated into Object references by bpy load context',recipe_sha256=hashlib.sha256((F/'transfer.py').read_bytes()).hexdigest(),saved_candidate=False,correction='Assign a copy to dst.objects; retain immutable requested name sequence for naming/material assignment. Actual source geometry and carrier checks unchanged.'),indent=2))
