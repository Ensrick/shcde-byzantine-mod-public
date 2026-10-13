"""New3256 immutable saved native consumer; previous4380 schema untouched."""
import argparse
import json
from pathlib import Path

from common import TRIAL,FROZEN,TRI_SHA,sha,arrays,load_authorities,validate_native,window_report,compact

parser=argparse.ArgumentParser()
parser.add_argument("--expected-samples-sha",required=True)
parser.add_argument("--output",type=Path,required=True)
args=parser.parse_args();assert not args.output.exists()
before={name:sha(TRIAL/name) for name in ("native_samples.npz","build.json")}
assert before["native_samples.npz"]==args.expected_samples_sha
authorities=load_authorities();raw=arrays(TRIAL/"native_samples.npz")
pinerror=validate_native(raw,authorities)
build=json.loads((TRIAL/"build.json").read_text())
assert build["source_sha256"]==authorities["setup"]["source_sha256"]
assert build["input_sha256"]==authorities["setup"]["input_sha256"]
assert build["native_samples_sha256"]==before["native_samples.npz"]
assert build["fixed_native_triangles_sha256"]==TRI_SHA
assert sha(build["candidate"])==build["candidate_sha256"]
start,end=build["native_review_frames"]
assert end-start==120 and start%120==0 and end<len(raw["positions"])
assert (raw["review_positions"]==raw["positions"][start:end+1]).all()
selected=window_report(raw,authorities,start,end)
cycles=[compact(window_report(raw,authorities,f-120,f)) for f in range(120,len(raw["positions"]),120)]
common_end=min(600,(len(raw["positions"])-1)//120*120)
common_window=window_report(raw,authorities,common_end-120,common_end)
all_actual=window_report(raw,authorities,0,len(raw["positions"])-1)
post_warmup=window_report(raw,authorities,240,len(raw["positions"])-1) if len(raw["positions"])>242 else None
after={name:sha(TRIAL/name) for name in before};assert after==before
authorities_after={p:sha(p) for p in FROZEN};assert authorities_after==authorities["authority_before"]
result={"status":"MEASURED_SAVED3256_ACTUAL_RAW; not contact/static/pixel/author acceptance",
    "recipe_sha256":sha(__file__),"common_sha256":sha(Path(__file__).with_name("common.py")),
    "native_inputs_before":before,"native_inputs_after":after,"candidate_sha256":build["candidate_sha256"],
    "input_binding_uv_proof":authorities["proof"],"attachment_world_error_m":pinerror,
    "selected_actual_cycle":selected,"all_actual_cycles_compact":cycles,
    "latest_common_original_reference_cycle":common_window,"all_actual_sample_descriptor":all_actual,
    "post_warmup_actual_sample_descriptor":post_warmup,"authorities_after":authorities_after,
    "limits":"References unavailable beyond genuine old0..600/R360..798 are named, never fabricated. Original1554 material points matched; new topology separately reported. All native motion unfiltered; no Blender or native writes.",
    "native_asset_writes":0,"raw_disk_copies":0,"native_blender_jobs_run":0}
args.output.parent.mkdir(parents=True,exist_ok=True)
args.output.write_text(json.dumps(result,indent=2)+"\n")
print(json.dumps({"output":str(args.output),"sha256":sha(args.output),
    "selected":compact(selected),"latest_common_reference":compact(common_window)},indent=2))
