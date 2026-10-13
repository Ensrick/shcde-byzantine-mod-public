"""Historical1554 raw diagnostic versus current4380, strictly read-only.

Compare identical actual clocks and corresponding original material points.
Old raw does not carry per-frame triangles; no contact/topology promotion claim.
"""
import json
import sys
from pathlib import Path

import numpy as np

from measure_bounce import EXPECTED, R36, describe, region_metrics, sha

old_root=R36.parent/"native_dense18_v2"
old_input=R36.parent/"input_dense18_v1/input.npz"
out=Path(sys.argv[1]);assert not out.exists()
assert sha(R36/"native_samples.npz")==EXPECTED["native_samples.npz"]
assert sha(old_root/"native_samples.npz")=="eac9999b7226ebfd9590e72bc815aed4e57482927054c8b977546ed576c5d622"
assert sha(old_input)=="988fcded208ac9a3a560c647b5018c5653747b35858d93a21f2ef624067e0e5b"
inputs={str(p):sha(p) for p in (old_root/"native_samples.npz",old_root/"pin_binding.npz",
    old_root/"setup.json",old_root/"build.json",old_input,R36/"native_samples.npz",R36/"pin_binding.npz")}
old=np.load(old_root/"native_samples.npz");new=np.load(R36/"native_samples.npz")
ob=np.load(old_root/"pin_binding.npz");nb=np.load(R36/"pin_binding.npz")
oi=np.load(old_input)
old_setup=json.loads((old_root/"setup.json").read_text())
new_setup=json.loads((R36/"setup.json").read_text())
for key in ("source_sha256","rest","quality","aggregate_vertex_mass_kg","wind","colliders","phase_mapping"):
    assert old_setup[key]==new_setup[key],("Protected environment differs",key)
assert old["positions"].shape==(601,1554,3) and new["positions"].shape==(799,4380,3)
assert np.array_equal(ob["positions"],oi["positions"])
for key in ("bound","targets","transforms"):
    assert np.array_equal(ob[key],nb[key]),("Attachment/torso differs",key)
rows=np.arange(1554)//37;cols=np.arange(1554)%37
new_rows=np.where(rows<=18,2*rows,rows+18)
mapped=new_rows*73+2*cols
rest_error=float(np.linalg.norm(ob["positions"]-nb["positions"][mapped],axis=1).max())
assert rest_error<1e-6
regions={"lower":np.flatnonzero(rows>=19),"hem":np.flatnonzero(rows>=37)}

def compensated(values,binding):
    T=binding["transforms"];inv=np.linalg.inv(T[np.arange(len(values))%120])
    local=np.einsum("fij,fvj->fvi",inv[:,:3,:3],values)+inv[:,None,:3,3]
    return np.einsum("ij,fvj->fvi",T[0,:3,:3],local)+T[0,:3,3]

old_q=compensated(old["positions"],ob)
new_q=compensated(new["positions"],nb)

def world_metrics(p):
    z=p[:,:,2];c=z.mean(axis=1)
    v=(z[2:]-z[:-2])*30;a=(z[2:]-2*z[1:-1]+z[:-2])*3600
    return {"median_vertex_vertical_p2p_mm":float(np.median(np.ptp(z,axis=0))*1000),
        "p95_vertex_vertical_speed_m_s":float(np.quantile(np.abs(v),.95)),
        "p95_vertex_vertical_acceleration_m_s2":float(np.quantile(np.abs(a),.95)),
        "centroid_vertical_p2p_mm":float(np.ptp(c)*1000),
        "centroid_net_vertical_change_mm":float((c[-1]-c[0])*1000)}

comparisons=[]
for start,end in ((240,360),(360,480),(480,600)):
    measurements={}
    for name,ids in regions.items():
        oq=old_q[start:end+1,ids];nq=new_q[start:end+1,mapped[ids]]
        od=region_metrics(oq,np.arange(len(ids)),60);nd=region_metrics(nq,np.arange(len(ids)),60)
        measurements[name]={"old1554_relative":od,"new4380_corresponding_relative":nd,
            "old1554_world":world_metrics(old["positions"][start:end+1,ids]),
            "new4380_corresponding_world":world_metrics(new["positions"][start:end+1,mapped[ids]])}
    old_seam=np.linalg.norm(old["positions"][end]-old["positions"][start],axis=1)
    new_seam=np.linalg.norm(new["positions"][end]-new["positions"][start],axis=1)
    comparisons.append({"frames":[start,end],"measurements":measurements,
        "separate_wrap":{"old1554_max_mm":float(old_seam.max()*1000),
            "new4380_max_mm":float(new_seam.max()*1000)}})

def density(p,t,mass_per_vertex,split,width):
    tri=np.asarray(t,dtype=np.int64)
    area=np.linalg.norm(np.cross(p[tri[:,1]]-p[tri[:,0]],p[tri[:,2]]-p[tri[:,0]]),axis=1)/2
    vertex_area=np.zeros(len(p));np.add.at(vertex_area,tri.ravel(),np.repeat(area/3,3))
    row=np.arange(len(p))//width;parts={}
    for name,mask in (("upper",row<=split),("lower",row>split)):
        part_area=float(vertex_area[mask].sum());mass=float(np.count_nonzero(mask)*mass_per_vertex)
        parts[name]={"vertex_count":int(np.count_nonzero(mask)),"allocated_rest_area_m2":part_area,
            "vertex_mass_sum_kg":mass,"equivalent_area_density_kg_m2":mass/part_area}
    return {"parts":parts,"total_rest_area_m2":float(area.sum()),
        "upper_lower_density_ratio":parts["upper"]["equivalent_area_density_kg_m2"]/parts["lower"]["equivalent_area_density_kg_m2"]}

result={"status":"HISTORICAL_RAW_DIAGNOSIS_ONLY; old adaptive-diagonal/contact failure remains blocked",
    "recipe_sha256":sha(__file__),"inputs_before":inputs,
    "native_old_triangle_proof":"MISSING: old raw has no triangles/per-frame connectivity; rest area uses exact stored input triangles only",
    "corresponding_rest_error_m":rest_error,"binding_transforms_targets_exact":True,
    "material_point_mapping":"Old(r,c)->new(2r,2c) forr<=18; otherwise(r+18,2c). Original1554 basis points exactly preserved.",
    "comparisons":comparisons,
    "mass_layout":{"old1554":density(ob["positions"],oi["triangles"],old_setup["mass_per_vertex_kg"],18,37),
        "new4380":density(nb["positions"],new["triangles"],new_setup["mass_per_vertex_kg"],36,73)},
    "confounds":"Refinement also changes point/edge spacing, rest graph and explicit TRIANGULATE-before-CLOTH connectivity. Same scalar spring/damping values are not evidence of mesh-independent fabric. Cannot isolate mass allocation as the sole cause.",
    "limits":"No old native/saved triangle or contact proof is reconstructed. No old model promotion, no topology guard weakening, no Blender/native jobs or raw writes.",
    "inputs_after":{p:sha(p) for p in inputs}}
assert result["inputs_after"]==inputs
out.parent.mkdir(parents=True,exist_ok=True);out.write_text(json.dumps(result,indent=2)+"\n")
summary=[]
for c in comparisons:
    summary.append({"frames":c["frames"],"measurements":{
        name:{"old_world":m["old1554_world"],"new_world":m["new4380_corresponding_world"],
            "old_relative_vertical_p2p_mm":m["old1554_relative"]["axes"]["vertical_z"]["native_p2p_mm"]["median"],
            "new_relative_vertical_p2p_mm":m["new4380_corresponding_relative"]["axes"]["vertical_z"]["native_p2p_mm"]["median"]}
        for name,m in c["measurements"].items()},"wrap":c["separate_wrap"]})
print(json.dumps({"output":str(out),"sha256":sha(out),"comparisons":summary,"mass_layout":result["mass_layout"]},indent=2))
