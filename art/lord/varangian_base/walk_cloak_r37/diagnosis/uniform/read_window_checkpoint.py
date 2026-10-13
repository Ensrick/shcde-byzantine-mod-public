"""Explicit earlier actual window, without substituting the saved selection."""
import json
import sys
from pathlib import Path
from common import TRIAL,FROZEN,sha,load_authorities,stable_checkpoint,validate_native,window_report,compact

outdir=Path(sys.argv[1]);end=int(sys.argv[2])
assert end>=120 and end%120==0
authorities=load_authorities();raw,attempts=stable_checkpoint(TRIAL/"checkpoint.npz")
pinerror=validate_native(raw,authorities);assert end<len(raw["positions"])
report=window_report(raw,authorities,end-120,end)
after={p:sha(p) for p in FROZEN};assert after==authorities["authority_before"]
out=outdir/f"UNIFORM_FRAME_{len(raw['positions'])-1:04d}_WINDOW_{end-120:04d}_{end:04d}.json"
assert not out.exists();out.parent.mkdir(parents=True,exist_ok=True)
result={"status":"PROVISIONAL_EXPLICIT_ACTUAL_WINDOW; not final selection or contact/visual acceptance",
    "recipe_sha256":sha(__file__),"common_sha256":sha(Path(__file__).with_name("common.py")),
    "actual_snapshot_last_frame":len(raw["positions"])-1,"stable_read_attempts":attempts,
    "input_binding_uv_proof":authorities["proof"],"attachment_world_error_m":pinerror,
    "actual_window":report,"authorities_after":after,"native_asset_writes":0,"raw_disk_copies":0}
out.write_text(json.dumps(result,indent=2)+"\n")
print(json.dumps({"output":str(out),"sha256":sha(out),"last_frame":len(raw["positions"])-1,
    "window":compact(report)},indent=2))
