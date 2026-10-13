"""Fresh world-space supplement; no edits to frozen consumers or motion.

Reads a stable actual raw checkpoint into memory, then compares world-space
cloth with matched R36 frames and the unchanged original pin/spine motion.
"""
import datetime
import hashlib
import io
import json
import sys
from pathlib import Path

import numpy as np

from measure_bounce import EXPECTED, R36, describe, sha

trial=Path(sys.argv[1]); expected_recipe=sys.argv[2]; outdir=Path(sys.argv[3])
checkpoint=trial/"checkpoint.npz"
profiles={
    "8a62b64b18cb99b251cc9ecebc5b4ad994c6330325c67bfc3075869af125bb98":(1.,10.,2.),
    "97333a59c140fc32439113a0941a1bdfde7aacf4fabceac0cb1a9b72aa528a93":(1.5,3.,.1)}
assert expected_recipe in profiles
attempts=[]
for attempt in range(3):
    try:
        before=sha(checkpoint);payload=checkpoint.read_bytes()
        memory_sha=hashlib.sha256(payload).hexdigest()
        with np.load(io.BytesIO(payload)) as archive:
            raw={key:archive[key] for key in archive.files}
        after=sha(checkpoint)
        assert before==memory_sha==after, "Concurrent checkpoint changed during read"
        attempts.append({"attempt":attempt+1,"before_sha256":before,"in_memory_sha256":memory_sha,
                         "after_sha256":after,"stable":True})
        break
    except Exception as error:
        attempts.append({"attempt":attempt+1,"stable":False,"error":repr(error)})
else:raise RuntimeError(("No stable checkpoint in bounded read",attempts))
del payload
assert sha(R36/"native_samples.npz")==EXPECTED["native_samples.npz"]
assert sha(R36/"pin_binding.npz")=="a39973f8c3bc9dca41480f24ff35a3db8bd7a3395c9e54ce8994d7d8b88ae2a4"
binding_sha=sha(trial/"pin_binding.npz")
binding={key:value for key,value in np.load(trial/"pin_binding.npz").items()}
base_binding={key:value for key,value in np.load(R36/"pin_binding.npz").items()}
for key in binding:assert np.array_equal(binding[key],base_binding[key]),("Binding differs",key)
assert sha(trial/"pin_binding.npz")==binding_sha
setup=json.loads((trial/"setup.json").read_text())
base_setup=json.loads((R36/"setup.json").read_text())
for key in ("source_sha256","input_sha256","physical_grid","pins","rest","mass_per_vertex_kg",
            "aggregate_vertex_mass_kg","wind","collision_profile","triangulation"):
    assert setup[key]==base_setup[key],("Protected profile differs",key)
assert setup["recipe_sha256"]==expected_recipe
air,structural,bend=profiles[expected_recipe]
for key,expected in {"air_damping":air,"tension_damping":structural,
    "compression_damping":structural,"shear_damping":structural,"bending_damping":bend,
    "mass":2.6825/4380,"tension_stiffness":22.,"compression_stiffness":22.,
    "shear_stiffness":22.,"bending_stiffness":.006,"pin_stiffness":1.}.items():
    assert np.isclose(setup["physical_controls"][key],expected,rtol=1e-6,atol=1e-9),("Profile differs",key)
assert np.all(raw["triangle_connectivity_sha256"]=="caef13facef5dc68b1123dfde67c629d0933eff303383a5fc1d3a5be06ce60b5")
tri=np.asarray(raw["triangles"],dtype=np.int64);minimum=np.argmin(tri,axis=1)
tri=tri[np.arange(len(tri))[:,None],(minimum[:,None]+np.arange(3))%3]
tri=tri[np.lexsort((tri[:,2],tri[:,1],tri[:,0]))]
assert hashlib.sha256(np.ascontiguousarray(tri).tobytes()).hexdigest()=="caef13facef5dc68b1123dfde67c629d0933eff303383a5fc1d3a5be06ce60b5"
base=np.load(R36/"native_samples.npz")
p=raw["positions"];assert p.shape[1:]==(4380,3) and np.isfinite(p).all()
assert int(raw["frame"])==len(p)-1 and len(p)>=121 and len(p)<=len(base["positions"])
phase=np.arange(len(p))%120
targets=binding["targets"][phase]
assert np.max(np.linalg.norm(p[:,binding["pins"]]-targets,axis=2))<1e-6
spine=binding["transforms"][phase,:3,3]
row=np.arange(4380)//73
regions={"lower_rows_37_to_59":np.flatnonzero(row>=37),"hem_rows_55_to_59":np.flatnonzero(row>=55)}

def metrics(q):
    z=q[:,:,2];centroid=z.mean(axis=1)
    vel=(z[2:]-z[:-2])*30
    acc=(z[2:]-2*z[1:-1]+z[:-2])*3600
    centroid_v=(centroid[2:]-centroid[:-2])*30
    centroid_a=(centroid[2:]-2*centroid[1:-1]+centroid[:-2])*3600
    return {"vertex_vertical_p2p_mm":describe(np.ptp(z,axis=0)*1000),
        "vertex_abs_vertical_speed_m_s":describe(np.abs(vel)),
        "vertex_abs_vertical_acceleration_m_s2":describe(np.abs(acc)),
        "centroid_vertical_p2p_mm":float(np.ptp(centroid)*1000),
        "centroid_abs_vertical_speed_m_s":describe(np.abs(centroid_v)),
        "centroid_abs_vertical_acceleration_m_s2":describe(np.abs(centroid_a)),
        "centroid_vertical_net_change_mm":float((centroid[-1]-centroid[0])*1000)}

cycles=[]
for end in range(120,len(p),120):
    start=end-120;measurements={}
    for region,ids in regions.items():
        b=metrics(base["positions"][start:end+1,ids]);c=metrics(p[start:end+1,ids])
        measurements[region]={"R36_world":b,"R37_trial_world":c,"ratios":{
            "median_vertex_vertical_p2p":c["vertex_vertical_p2p_mm"]["median"]/b["vertex_vertical_p2p_mm"]["median"],
            "p95_vertex_vertical_speed":c["vertex_abs_vertical_speed_m_s"]["p95"]/b["vertex_abs_vertical_speed_m_s"]["p95"],
            "p95_vertex_vertical_acceleration":c["vertex_abs_vertical_acceleration_m_s2"]["p95"]/b["vertex_abs_vertical_acceleration_m_s2"]["p95"],
            "centroid_vertical_p2p":c["centroid_vertical_p2p_mm"]/b["centroid_vertical_p2p_mm"]}}
    cycles.append({"frames":[start,end],"cloth_world_space":measurements,
        "unchanged_original_reference":{"pins_world":metrics(targets[start:end+1]),
            "spine_origin_world":metrics(spine[start:end+1,None,:])}})
result={"status":"PROVISIONAL_WORLD_SPACE_SUPPLEMENT; no motion edits or visual acceptance",
    "collection_utc":datetime.datetime.now(datetime.timezone.utc).isoformat(),"recipe_sha256":sha(__file__),
    "native_recipe_sha256":expected_recipe,"source_baseline_sha256":EXPECTED["native_samples.npz"],
    "checkpoint_path":str(checkpoint),"snapshot_last_actual_frame":len(p)-1,
    "stable_read_attempts":attempts,"setup_sha256":sha(trial/"setup.json"),"binding_sha256":binding_sha,
    "coordinate_frame":"Original native world-space, no torso subtraction; Z is vertical, native metres at60fps",
    "comparisons":cycles,"limit":"Initial/transient cycles remain distinct. Inertial lag can increase body-relative amplitude while reducing visible world motion; assess both and the complete actual video. No wrap used in derivatives.",
    "native_blender_jobs_run":0,"native_asset_writes":0,"raw_disk_copies_created":0}
out=outdir/f"WORLD_FRAME_{len(p)-1:04d}.json";assert not out.exists()
out.parent.mkdir(parents=True,exist_ok=True);out.write_text(json.dumps(result,indent=2)+"\n")
print(json.dumps({"output":str(out),"sha256":sha(out),"last_frame":len(p)-1,
    "last_cycle":cycles[-1]},indent=2))
