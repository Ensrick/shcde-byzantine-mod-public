"""Sash-only candidate; other queued R4 equipment changes remain separate."""
import bpy, sys, json, hashlib
from pathlib import Path
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import sash_fit
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
source=HERE/'_source/baseline.blend'
assert sha(source)=='bf2cf94c85ae955d2f882a24b18794f50140eb362426293617f8ca3015514f09'
bpy.ops.wm.open_mainfile(filepath=str(source))
bpy.context.preferences.filepaths.save_version=0
wrap, report=sash_fit.apply()
bpy.ops.file.pack_all()
dest=HERE/'_work/Mameluke_Fitted_Sash_R4.blend'
bpy.ops.wm.save_as_mainfile(filepath=str(dest),compress=True)
report.update({'source_sha256':sha(source),'candidate':str(dest),'candidate_sha256':sha(dest),
               'active_wrap':wrap.name,'scope':'Sash geometry only; original pose, hands, weapons and armor retained for this isolated review.',
               'author_review':'pending','installed':False})
(HERE/'sash_manifest.json').write_text(json.dumps(report,indent=2))
print('## sash fit',json.dumps(report),flush=True)
