"""Strict3256 stable raw checkpoint reader; latest complete real cycle only."""
import datetime
import json
import sys
from pathlib import Path

from common import TRIAL,FROZEN,sha,load_authorities,stable_checkpoint,validate_native,window_report,compact

outdir=Path(sys.argv[1])
authorities=load_authorities()
raw,attempts=stable_checkpoint(TRIAL/"checkpoint.npz")
pinerror=validate_native(raw,authorities)
last=len(raw["positions"])-1
end=last//120*120;assert end>=120,"Not one complete actual cycle yet"
report=window_report(raw,authorities,end-120,end)
after={p:sha(p) for p in FROZEN};assert after==authorities["authority_before"]
result={"status":"PROVISIONAL3256_RUNNING_RAW; no saved/contact/visual/author acceptance",
    "collection_utc":datetime.datetime.now(datetime.timezone.utc).isoformat(),
    "recipe_sha256":sha(__file__),"common_sha256":sha(Path(__file__).with_name("common.py")),
    "actual_snapshot_last_frame":last,"checkpoint":str(TRIAL/"checkpoint.npz"),
    "stable_read_attempts":attempts,"input_binding_uv_proof":authorities["proof"],
    "attachment_world_error_m":pinerror,"latest_complete_actual_cycle":report,
    "authorities_before":authorities["authority_before"],"authorities_after":after,
    "limits":"Original1554 material point correspondence, full new topology separately. Sequential actual world/body-relative samples only. No invented old reference beyond600/currentR36 beyond798. No raw copies/filter/Blender.",
    "native_blender_jobs_run":0,"native_asset_writes":0,"raw_disk_copies_created":0}
out=outdir/f"UNIFORM_FRAME_{last:04d}.json";assert not out.exists()
out.parent.mkdir(parents=True,exist_ok=True);out.write_text(json.dumps(result,indent=2)+"\n")
print(json.dumps({"output":str(out),"sha256":sha(out),"last_frame":last,"latest_cycle":compact(report)},indent=2))
