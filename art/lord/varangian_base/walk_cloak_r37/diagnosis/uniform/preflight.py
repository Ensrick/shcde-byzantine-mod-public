"""Actual authority/schema preflight with in-memory negative fixtures only."""
import json
import sys
from pathlib import Path

from common import TRIAL,FROZEN,sha,load_authorities,stable_checkpoint,validate_native,validate_rest_and_uv

out=Path(sys.argv[1]);assert not out.exists()
a=load_authorities();raw,attempts=stable_checkpoint(TRIAL/"checkpoint.npz")
pinerror=validate_native(raw,a)
cases=[]
def rejected(name,fn):
    try:fn()
    except (AssertionError,ValueError,IndexError,KeyError) as error:
        cases.append({"name":name,"result":"EXPECTED_REJECTION","exception":type(error).__name__,"detail":str(error)})
    else:raise AssertionError(("Bad fixture accepted",name))

import numpy as np
fit=json.loads(Path("C:/CodexArtBackups/lord-varangian/walk_cloak_r37/input_uniform_v1/fit.json").read_text())
fixture=dict(a["input"]);fixture["positions"]=fixture["positions"].copy();fixture["positions"][0,0]+=.001
rejected("one original rest knot moved1mm",lambda:validate_rest_and_uv(fixture,a["old_input"],fit))
fixture=dict(a["input"]);fixture["uv"]=fixture["uv"].copy();fixture["uv"][0,0]+=.001
rejected("one original UV corner changed",lambda:validate_rest_and_uv(fixture,a["old_input"],fit))
fixture=dict(a["input"]);fixture["triangles"]=fixture["triangles"].copy();fixture["triangles"][0]=fixture["triangles"][0,::-1]
rejected("rest triangle reversed winding",lambda:validate_rest_and_uv(fixture,a["old_input"],fit))
badfit=dict(fit);badfit["original_knot_indices"]=list(fit["original_knot_indices"]);badfit["original_knot_indices"][703]+=1
rejected("wrong original material point map",lambda:validate_rest_and_uv(a["input"],a["old_input"],badfit))
fixture=dict(raw);fixture["positions"]=fixture["positions"].copy();fixture["positions"][0,17,1]+=.001
rejected("native sewn target moved1mm",lambda:validate_native(fixture,a))
fixture=dict(raw);fixture["triangle_connectivity_sha256"]=fixture["triangle_connectivity_sha256"][:-1]
rejected("missing per-frame triangle proof",lambda:validate_native(fixture,a))
fixture=dict(raw);fixture["positions"]=np.zeros((len(raw["positions"]),4380,3))
rejected("wrong4380 topology in new3256 consumer",lambda:validate_native(fixture,a))
assert {p:sha(p) for p in FROZEN}==a["authority_before"]
result={"status":"PASS_ACTUAL_AUTHORITIES_AND7_NEGATIVE_FIXTURES; not motion/contact/visual acceptance",
    "recipe_sha256":sha(__file__),"common_sha256":sha(Path(__file__).with_name("common.py")),
    "input_binding_uv_proof":a["proof"],"actual_checkpoint_last_frame":len(raw["positions"])-1,
    "stable_read_attempts":attempts,"attachment_world_error_m":pinerror,"negative_fixtures":cases,
    "native_asset_writes":0,"raw_disk_copies":0,"native_blender_jobs_run":0}
out.parent.mkdir(parents=True,exist_ok=True);out.write_text(json.dumps(result,indent=2)+"\n")
print(json.dumps({"output":str(out),"sha256":sha(out),"status":result["status"],"cases":len(cases)},indent=2))
