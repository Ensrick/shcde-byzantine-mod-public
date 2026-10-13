"""Fresh supplement: actual final uniform versus displayedR36 review epoch.

Same original material points/body phase, explicitly different native settling
epochs. Includes unwrapped jerk; cannot replace the actual selected/raw proof.
"""
import json
import sys
from pathlib import Path

import numpy as np

from common import TRIAL,R36,sha,arrays,load_authorities,validate_native,compensate,world_metrics,describe,FROZEN
from measure_bounce import region_metrics

out=Path(sys.argv[1]);assert not out.exists()
authority=load_authorities()
expected={"native_samples.npz":"941a2ce7ea8dca850310ffb74b31c27b3d4b35c77ea88e38699ed40baae2a2a6",
    "build.json":"ecd9888f7fd4eed44d1c4b08278473429d6be72492cc7a520edc583c3f07465e"}
before={k:sha(TRIAL/k) for k in expected};assert before==expected
raw=arrays(TRIAL/"native_samples.npz");pinerror=validate_native(raw,authority)
build=json.loads((TRIAL/"build.json").read_text())
assert build["candidate_sha256"]=="cf2dbb7905a9c83be2d3a02f9ea6a91116cf0ad6ae6500388718d7589be1a092"
assert sha(build["candidate"])==build["candidate_sha256"]
new_start,new_end=build["native_review_frames"];assert [new_start,new_end]==[840,960]
old_start,old_end=600,720
assert raw["positions"].shape==(961,3256,3)
uniform=raw["positions"];r36=authority["r36_raw"]["positions"]
relative_uniform=compensate(uniform,authority["binding"])
relative_r36=compensate(r36,authority["binding"])
oldrows=np.arange(1554)//37
groups={"lower_original_rows19_41":np.flatnonzero(oldrows>=19),
        "hem_original_rows37_41":np.flatnonzero(oldrows>=37)}

def temporal_extra(p):
    # Non-periodic third finite difference on actual samples, no cyclic wrap.
    j=(p[3:]-3*p[2:-1]+3*p[1:-2]-p[:-3])*60**3
    centroid=p.mean(axis=1)
    cj=(centroid[3:]-3*centroid[2:-1]+3*centroid[1:-2]-centroid[:-3])*60**3
    drift=p[-1]-p[0]
    return {"point_abs_vertical_jerk_m_s3":describe(np.abs(j[:,:,2])),
        "point_jerk_vector_norm_m_s3":describe(np.linalg.norm(j,axis=2)),
        "centroid_abs_vertical_jerk_m_s3":describe(np.abs(cj[:,2])),
        "centroid_jerk_vector_norm_m_s3":describe(np.linalg.norm(cj,axis=1)),
        "point_net_drift_vector_mm":describe(np.linalg.norm(drift,axis=1)*1000),
        "centroid_net_drift_vector_mm":float(np.linalg.norm(centroid[-1]-centroid[0])*1000),
        "limit":"Discrete third derivative at60fps on118 interior sequential intervals; not continuous/subframe physics or inferred anatomical motion."}

comparison={}
for name,originalids in groups.items():
    ui=authority["uniform_map"][originalids];ri=authority["r36_map"][originalids]
    u=uniform[new_start:new_end+1,ui];r=r36[old_start:old_end+1,ri]
    uq=relative_uniform[new_start:new_end+1,ui];rq=relative_r36[old_start:old_end+1,ri]
    item={}
    for label,world,relative in (("uniform3256_840_960",u,uq),("displayedR36_600_720",r,rq)):
        item[label]={"world":world_metrics(world),"relative":region_metrics(relative,np.arange(len(originalids)),60),
            "world_extra":temporal_extra(world),"relative_extra":temporal_extra(relative),
            "matched_original_material_points":len(originalids)}
    uv=item["uniform3256_840_960"];rv=item["displayedR36_600_720"]
    item["ratio_uniform_over_displayedR36"]={
        "world_median_point_vertical_p2p":uv["world"]["vertex_vertical_p2p_mm"]["median"]/rv["world"]["vertex_vertical_p2p_mm"]["median"],
        "world_p95_vertical_speed":uv["world"]["vertex_abs_vertical_speed_m_s"]["p95"]/rv["world"]["vertex_abs_vertical_speed_m_s"]["p95"],
        "world_p95_vertical_acceleration":uv["world"]["vertex_abs_vertical_acceleration_m_s2"]["p95"]/rv["world"]["vertex_abs_vertical_acceleration_m_s2"]["p95"],
        "world_p95_vertical_jerk":uv["world_extra"]["point_abs_vertical_jerk_m_s3"]["p95"]/rv["world_extra"]["point_abs_vertical_jerk_m_s3"]["p95"],
        "world_centroid_vertical_p2p":uv["world"]["centroid_vertical_p2p_mm"]/rv["world"]["centroid_vertical_p2p_mm"],
        "relative_median_point_vertical_p2p":uv["relative"]["axes"]["vertical_z"]["native_p2p_mm"]["median"]/rv["relative"]["axes"]["vertical_z"]["native_p2p_mm"]["median"],
        "relative_median_point_foreaft_p2p":uv["relative"]["axes"]["fore_aft_y"]["native_p2p_mm"]["median"]/rv["relative"]["axes"]["fore_aft_y"]["native_p2p_mm"]["median"]}
    comparison[name]=item
us=np.linalg.norm(uniform[960]-uniform[840],axis=1)
rs=np.linalg.norm(r36[720]-r36[600],axis=1)
result={"status":"ACTUAL_REVIEW_EPOCH_DIAGNOSIS; not natural/heavy/contact/static/pixel/author acceptance",
    "recipe_sha256":sha(__file__),"common_sha256":sha(Path(__file__).with_name("common.py")),
    "native_authority":before,"candidate_sha256":build["candidate_sha256"],
    "input_binding_uv_proof":authority["proof"],"attachment_world_error_m":pinerror,
    "comparison":comparison,"uniform_actual_frames":[840,960],"displayedR36_actual_frames":[600,720],
    "clock_limit":"Same protectedbodyphase0..120 and same originalmaterialpoints; DIFFERENT actual native settlingepochs840..960 vs600..720. Distinct from identical-clock comparisons and not causal isolation.",
    "separate_full_native_wrap":{"uniform_max_gap_mm":float(us.max()*1000),"uniform_rms_gap_mm":float(np.sqrt(np.mean(us**2))*1000),
        "displayedR36_max_gap_mm":float(rs.max()*1000),"displayedR36_rms_gap_mm":float(np.sqrt(np.mean(rs**2))*1000)},
    "native_inputs_after":{k:sha(TRIAL/k) for k in expected},"authorities_after":{p:sha(p) for p in FROZEN},
    "native_blender_jobs_run":0,"native_asset_writes":0,"raw_disk_copies_created":0}
assert result["native_inputs_after"]==before and result["authorities_after"]==authority["authority_before"]
out.parent.mkdir(parents=True,exist_ok=True);out.write_text(json.dumps(result,indent=2)+"\n")
print(json.dumps({"output":str(out),"sha256":sha(out),"ratios":{k:v["ratio_uniform_over_displayedR36"] for k,v in comparison.items()},
    "world_hem":{"uniform":comparison["hem_original_rows37_41"]["uniform3256_840_960"]["world"],
        "R36":comparison["hem_original_rows37_41"]["displayedR36_600_720"]["world"]},
    "wrap":result["separate_full_native_wrap"]},indent=2))
