# Air-only1.5 checkpoint reader, derived from fixed damping readerSHA 765170574a860ae850d78bae42382b4f7b63010e7090ef46f5961b65a0dddc96
"""Stable in-memory read of a running native checkpoint; provisional only.

Never duplicates raw data on disk or modifies native files. Requires an actual
complete 120-interval cycle and compares the identical baseline frame ranges.
"""
import datetime
import hashlib
import io
import json
import sys
from pathlib import Path

import numpy as np

from measure_bounce import EXPECTED, R36, region_metrics, sha

trial = Path(sys.argv[1]); out_dir = Path(sys.argv[2])
checkpoint = trial/"checkpoint.npz"
attempts = []
for attempt in range(3):
    try:
        before = sha(checkpoint)
        payload = checkpoint.read_bytes()
        memory_sha = hashlib.sha256(payload).hexdigest()
        with np.load(io.BytesIO(payload)) as archive:
            raw = {key:archive[key] for key in archive.files}
        after = sha(checkpoint)
        assert before == memory_sha == after, "Checkpoint changed during stable read"
        attempts.append({"attempt":attempt+1,"before_sha256":before,
            "in_memory_sha256":memory_sha,"after_sha256":after,"stable":True})
        break
    except Exception as error:
        attempts.append({"attempt":attempt+1,"stable":False,"error":repr(error)})
else:
    raise RuntimeError(("No stable checkpoint within three bounded attempts",attempts))
del payload
assert sha(R36/"native_samples.npz") == EXPECTED["native_samples.npz"]
assert sha(R36/"pin_binding.npz") == "a39973f8c3bc9dca41480f24ff35a3db8bd7a3395c9e54ce8994d7d8b88ae2a4"
binding_sha = sha(trial/"pin_binding.npz")
with np.load(trial/"pin_binding.npz") as archive:
    binding = {key:archive[key] for key in archive.files}
with np.load(R36/"pin_binding.npz") as archive:
    base_binding = {key:archive[key] for key in archive.files}
for key in binding:
    assert np.array_equal(binding[key],base_binding[key]),("Protected binding differs",key)
assert sha(trial/"pin_binding.npz") == binding_sha
base=np.load(R36/"native_samples.npz")
setup=json.loads((trial/"setup.json").read_text())
base_setup=json.loads((R36/"setup.json").read_text())
for key in ("source_sha256","input_sha256","physical_grid","pins","rest","mass_per_vertex_kg",
            "aggregate_vertex_mass_kg","wind","collision_profile","triangulation"):
    assert setup[key] == base_setup[key],("Protected setup differs",key)
assert setup["recipe_sha256"] == "97333a59c140fc32439113a0941a1bdfde7aacf4fabceac0cb1a9b72aa528a93"
assert setup["change_from_R36"] == {"air_damping":[1,1.5]}
for key,expected in {"air_damping":1.5,"tension_damping":3.,"compression_damping":3.,
    "shear_damping":3.,"bending_damping":.1,"tension_stiffness":22.,
    "compression_stiffness":22.,"shear_stiffness":22.,"bending_stiffness":.006,
    "mass":2.6825/4380,"pin_stiffness":1.}.items():
    assert np.isclose(setup["physical_controls"][key],expected,rtol=1e-6,atol=1e-9),("Air-only profile differs",key)
assert np.all(raw["triangle_connectivity_sha256"] == "caef13facef5dc68b1123dfde67c629d0933eff303383a5fc1d3a5be06ce60b5")
triangles=np.asarray(raw["triangles"],dtype=np.int64)
minimum=np.argmin(triangles,axis=1)
canonical=triangles[np.arange(len(triangles))[:,None],(minimum[:,None]+np.arange(3))%3]
canonical=canonical[np.lexsort((canonical[:,2],canonical[:,1],canonical[:,0]))]
assert hashlib.sha256(np.ascontiguousarray(canonical).tobytes()).hexdigest() == "caef13facef5dc68b1123dfde67c629d0933eff303383a5fc1d3a5be06ce60b5"
p=raw["positions"]
assert p.shape[1:] == (4380,3) and np.isfinite(p).all()
assert int(raw["frame"]) == len(p)-1
assert len(p) >= 121, "Fewer than one actual complete cycle; no provisional cycle comparison"
assert len(p) <= len(base["positions"]), "Identical-frame baseline unavailable beyond798"

def compensate(values):
    transforms=binding["transforms"]
    inv=np.linalg.inv(transforms[np.arange(len(values))%120])
    local=np.einsum("fij,fvj->fvi",inv[:,:3,:3],values)+inv[:,None,:3,3]
    return np.einsum("ij,fvj->fvi",transforms[0,:3,:3],local)+transforms[0,:3,3]

fixed=compensate(p)
baseline=compensate(base["positions"][:len(p)])
pin_error=float(np.max(np.linalg.norm(fixed[:,raw.get("pins",binding["pins"])]-
    fixed[0,binding["pins"]],axis=2)))
assert pin_error < 1e-6
row=np.arange(4380)//73
mask=np.ones(4380,dtype=bool);mask[binding["pins"]]=False
regions={"shoulder_rows_1_to_16":np.flatnonzero(mask&(row>=1)&(row<=16)),
    "upper_rows_0_to_36":np.flatnonzero(mask&(row<=36)),
    "lower_rows_37_to_59":np.flatnonzero(mask&(row>=37)),
    "hem_rows_55_to_59":np.flatnonzero(mask&(row>=55))}
cycles=[]
for end in range(120,len(p),120):
    start=end-120
    measurements={}
    for region,ids in regions.items():
        b=region_metrics(baseline[start:end+1],ids,60)
        c=region_metrics(fixed[start:end+1],ids,60)
        measurements[region]={}
        for axis in ("vertical_z","fore_aft_y"):
            measurements[region][axis]={}
            for metric,stat in (("native_p2p_mm","median"),
                ("detrended_oscillation_p2p_mm","median"),
                ("velocity_abs_m_s","p95"),("acceleration_abs_m_s2","p95")):
                bv=b["axes"][axis][metric][stat];cv=c["axes"][axis][metric][stat]
                measurements[region][axis][f"{metric}_{stat}"]={"R36":bv,"R37_trial":cv,
                    "ratio_trial_over_baseline":cv/bv if bv>1e-12 else None}
    bseam=np.linalg.norm(baseline[end]-baseline[start],axis=1)
    cseam=np.linalg.norm(fixed[end]-fixed[start],axis=1)
    cycles.append({"frames":[start,end],"motion_comparison":measurements,
        "separate_wrap":{"R36_max_gap_mm":float(bseam.max()*1000),
            "R37_max_gap_mm":float(cseam.max()*1000),
            "R36_rms_gap_mm":float(np.sqrt(np.mean(bseam**2))*1000),
            "R37_rms_gap_mm":float(np.sqrt(np.mean(cseam**2))*1000)}})
result={"status":"PROVISIONAL_RUNNING_NATIVE_CHECKPOINT; no saved/settled/contact/visual/author acceptance",
    "collection_utc":datetime.datetime.now(datetime.timezone.utc).isoformat(),
    "recipe_sha256":sha(__file__),"metrics_helper_sha256":sha(Path(__file__).with_name("measure_bounce.py")),
    "checkpoint_path":str(checkpoint),"snapshot_last_actual_frame":len(p)-1,
    "profile_change":setup["change_from_R36"],"physical_controls":setup["physical_controls"],
    "stable_read_attempts":attempts,"setup_sha256":sha(trial/"setup.json"),
    "binding_sha256":binding_sha,"protected_baseline_sha256":EXPECTED["native_samples.npz"],
    "attachment_compensation_error_m":pin_error,"comparisons":cycles,
    "limit":"First cycles include initial settling. Ratios compare identical actual frames, not final steadiness. No raw duplication, filtering, saved candidate or geometry contact claim.",
    "native_blender_jobs_run":0,"native_asset_writes":0,"raw_disk_copies_created":0}
out=out_dir/f"PROVISIONAL_FRAME_{len(p)-1:04d}.json"
assert not out.exists();out.parent.mkdir(parents=True,exist_ok=True)
out.write_text(json.dumps(result,indent=2)+"\n")
print(json.dumps({"output":str(out),"sha256":sha(out),
    "last_frame":len(p)-1,"comparisons":cycles},indent=2))
