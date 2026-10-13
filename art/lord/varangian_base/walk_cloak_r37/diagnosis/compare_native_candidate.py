"""Apply the same co-moving motion descriptors to a separately frozen trial.

No Blender, raw modification, motion filtering, or loop-window selection. Uses
the window the native build actually saved, and refuses changed source/input,
grid, connectivity, pin binding, and supplied candidate signatures.
"""
import argparse
import hashlib
import json
from pathlib import Path

import numpy as np

from measure_bounce import R36, EXPECTED, region_metrics, sha

parser = argparse.ArgumentParser()
parser.add_argument("--candidate-root", type=Path, required=True)
parser.add_argument("--expected-samples-sha", required=True)
parser.add_argument("--output", type=Path, required=True)
args = parser.parse_args()
assert not args.output.exists()
trial = args.candidate_root
frozen = {name: sha(trial/name) for name in ("native_samples.npz", "setup.json", "build.json", "pin_binding.npz")}
assert frozen["native_samples.npz"] == args.expected_samples_sha
assert sha(R36/"native_samples.npz") == EXPECTED["native_samples.npz"]
assert sha(R36/"pin_binding.npz") == "a39973f8c3bc9dca41480f24ff35a3db8bd7a3395c9e54ce8994d7d8b88ae2a4"
base = np.load(R36/"native_samples.npz")
raw = np.load(trial/"native_samples.npz")
binding = np.load(trial/"pin_binding.npz")
base_binding = np.load(R36/"pin_binding.npz")
setup = json.loads((trial/"setup.json").read_text())
base_setup = json.loads((R36/"setup.json").read_text())
build = json.loads((trial/"build.json").read_text())
for key in ("source_sha256", "input_sha256", "physical_grid", "pins", "rest", "collision_profile", "triangulation"):
    assert setup[key] == base_setup[key], ("Protected setup differs", key)
for key in binding.files:
    assert np.array_equal(binding[key], base_binding[key]), ("Binding differs", key)
for key in ("pins", "faces"):
    assert np.array_equal(raw[key], base[key]), ("Native structure differs", key)
assert build["fixed_native_triangles_sha256"] == "caef13facef5dc68b1123dfde67c629d0933eff303383a5fc1d3a5be06ce60b5"
assert np.all(raw["triangle_connectivity_sha256"] == build["fixed_native_triangles_sha256"])
triangles = np.asarray(raw["triangles"], dtype=np.int64)
minimum = np.argmin(triangles, axis=1)
canonical = triangles[np.arange(len(triangles))[:,None],(minimum[:,None]+np.arange(3))%3]
canonical = canonical[np.lexsort((canonical[:,2],canonical[:,1],canonical[:,0]))]
actual_triangle_sha = hashlib.sha256(np.ascontiguousarray(canonical).tobytes()).hexdigest()
assert actual_triangle_sha == build["fixed_native_triangles_sha256"], "Actual recorded triangle array differs"
p = raw["positions"]
assert p.shape[1:] == (4380,3)
assert np.array_equal(raw["frames"], np.arange(len(p)))
start, end = build["native_review_frames"]
assert end-start == 120 and start%120 == 0 and end < len(p)
assert np.array_equal(raw["review_positions"], p[start:end+1])
transforms = binding["transforms"]
inv = np.linalg.inv(transforms[np.arange(len(p))%120])
local = np.einsum("fij,fvj->fvi", inv[:,:3,:3], p) + inv[:,None,:3,3]
fixed = np.einsum("ij,fvj->fvi", transforms[0,:3,:3], local) + transforms[0,:3,3]
pin_error = float(np.max(np.linalg.norm(fixed[:,raw["pins"]]-fixed[0,raw["pins"]],axis=2)))
assert pin_error < 1e-6
row = np.arange(4380)//73
mask = np.ones(4380,dtype=bool);mask[raw["pins"]] = False
regions = {"all_unpinned": np.flatnonzero(mask),
    "upper_rows_0_to_36": np.flatnonzero(mask&(row<=36)),
    "lower_rows_37_to_59": np.flatnonzero(mask&(row>=37)),
    "hem_rows_55_to_59": np.flatnonzero(mask&(row>=55)),
    "shoulder_rows_1_to_16": np.flatnonzero(mask&(row>=1)&(row<=16))}
metrics = {name:region_metrics(fixed[start:end+1], ids,60) for name,ids in regions.items()}
all_actual_metrics = {name:region_metrics(fixed, ids,60) for name,ids in regions.items()}
post_warmup_metrics = ({name:region_metrics(fixed[240:], ids,60) for name,ids in regions.items()}
                      if len(fixed) > 242 else None)
cycles = []
for end_frame in range(120,len(p),120):
    seam = np.linalg.norm(fixed[end_frame]-fixed[end_frame-120],axis=1)
    cycles.append({"start":end_frame-120,"end":end_frame,"max_gap_mm":float(seam.max()*1000),
        "rms_gap_mm":float(np.sqrt(np.mean(seam**2))*1000)})
selected_seam = np.linalg.norm(fixed[end]-fixed[start],axis=1)
result = {"status":"READ_ONLY_CANDIDATE_MEASUREMENT; not visual/contact acceptance",
    "recipe_sha256":sha(__file__), "metrics_helper_sha256":sha(Path(__file__).with_name("measure_bounce.py")),
    "candidate_inputs_before":frozen,"frames":[start,end],"fps":60,
    "coordinate_frame":"T0 @ inverse(Tphase) @ world_point; frame-0 world x,y,z",
    "attachment_compensation_error_m":pin_error,"selected_metrics":metrics,
    "all_actual_sample_frames":[0,len(fixed)-1],"all_actual_metrics":all_actual_metrics,
    "post_warmup_sample_frames":[240,len(fixed)-1] if post_warmup_metrics else None,
    "post_warmup_metrics":post_warmup_metrics,"actual_aligned_cycles":cycles,
    "separate_selected_wrap":{"max_gap_mm":float(selected_seam.max()*1000),
        "rms_gap_mm":float(np.sqrt(np.mean(selected_seam**2))*1000),
        "implied_wrap_speed_max_m_s":float(selected_seam.max()*60),
        "limit":"Boundary reset only. Never included in any interior derivative."},
    "limit":"Same protected-rig compensation and metrics as R36. No fabricated cycle closure. Different native times can have different transient state; compare full visual drape and later cycles too.",
    "native_asset_writes":0,"native_blender_jobs_run":0,
    "candidate_inputs_after":{name:sha(trial/name) for name in frozen}}
assert result["candidate_inputs_after"] == frozen
args.output.parent.mkdir(parents=True,exist_ok=True)
args.output.write_text(json.dumps(result,indent=2)+"\n")
print(json.dumps({"output":str(args.output),"sha256":sha(args.output),"frames":[start,end],
    "region_excursion_mm":{name:{axis:metrics[name]["axes"][axis]["native_p2p_mm"]["median"]
        for axis in ("vertical_z","fore_aft_y")} for name in regions}},indent=2))
