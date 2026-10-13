"""New3256 diagnostic schema; previous4380 consumers remain untouched."""
import hashlib
import io
import json
import sys
from pathlib import Path

import numpy as np

OWN=Path(__file__).resolve().parent
sys.path.insert(0,str(OWN.parent))
from measure_bounce import region_metrics, describe

R36=Path("C:/CodexArtBackups/lord-varangian/walk_cloak_r36/native_bilinear_fixed_v1")
OLD=R36.parent/"native_dense18_v2"
OLD_INPUT=R36.parent/"input_dense18_v1/input.npz"
INPUT=Path("C:/CodexArtBackups/lord-varangian/walk_cloak_r37/input_uniform_v1")
TRIAL=INPUT.parent/"uniform_v1"
TRI_SHA="ccc32216418f09076e76ad18e5a2dd5387d305390d5af9b6dcf6b2a70f7c1108"
RECIPE_SHA="bbe1db7f4c82cd44397ca56c88ae2bb93d26de38d2d5ee2a646aeb177adcdd96"
FROZEN={
    str(INPUT/"input.npz"):"ec0f9e65202df47ae39ec071723ed5028d44d6b8747189948f1838469979913f",
    str(INPUT/"fit.json"):"ef76587da063c3dcfd045d00be095925be0e2f3c77b2a02c8dfdf78601186de3",
    str(INPUT/"exact_gate.json"):"2ae761dfe06dd439fe03cace454aae8a82b789182587bb5e1c8c11319345ee51",
    str(TRIAL/"setup.json"):"5675f443c21de5058e3b81f863e6a95a4a545a2026f07ead7c49d61c8aab3e26",
    str(TRIAL/"pin_binding.npz"):"b6280c718c74847502d4abf3be31963d79bf8eb51c75dbddfbbbb53ddb0a0eac",
    str(OLD_INPUT):"988fcded208ac9a3a560c647b5018c5653747b35858d93a21f2ef624067e0e5b",
    str(OLD/"native_samples.npz"):"eac9999b7226ebfd9590e72bc815aed4e57482927054c8b977546ed576c5d622",
    str(R36/"native_samples.npz"):"29bf992064b16416427238a40facb7e247a95aecc9af14501cd4d1a6b961d3f5",
    str(R36/"pin_binding.npz"):"a39973f8c3bc9dca41480f24ff35a3db8bd7a3395c9e54ce8994d7d8b88ae2a4",
}

def sha(path):
    with Path(path).open("rb") as stream:return hashlib.file_digest(stream,"sha256").hexdigest()

def arrays(path):
    with np.load(path,allow_pickle=False) as archive:return {k:archive[k] for k in archive.files}

def triangle_sha(t):
    t=np.asarray(t,dtype=np.int64);minimum=np.argmin(t,axis=1)
    t=t[np.arange(len(t))[:,None],(minimum[:,None]+np.arange(3))%3]
    t=t[np.lexsort((t[:,2],t[:,1],t[:,0]))]
    return hashlib.sha256(np.ascontiguousarray(t).tobytes()).hexdigest()

def validate_rest_and_uv(data,old,fit):
    assert data["positions"].shape==(3256,3) and data["faces"].shape==(3132,4)
    assert data["triangles"].shape==(6264,3) and data["uv"].shape==(12528,2)
    assert triangle_sha(data["triangles"])==TRI_SHA
    oldrows=np.arange(1554)//37;oldcols=np.arange(1554)%37
    rowmap=np.where(oldrows<=18,oldrows,18+3*(oldrows-18))
    mapped=rowmap*37+oldcols
    assert np.array_equal(mapped,np.asarray(fit["original_knot_indices"]))
    assert len(np.unique(mapped))==1554
    assert np.array_equal(data["positions"][mapped],old["positions"]),"Original rest knot moved"
    assert np.array_equal(data["pins"],old["pins"])
    assert np.array_equal(data["positions"][data["pins"]],old["positions"][old["pins"]])
    olduv=old["uv"].reshape(41,36,4,2);newuv=data["uv"].reshape(87,36,4,2)
    exact_corners=0
    for r in range(41):
        first=r if r<18 else 18+3*(r-18)
        last=first if r<18 else first+2
        assert np.array_equal(newuv[first,:,:2],olduv[r,:,:2]),("Original top UV corners moved",r)
        assert np.array_equal(newuv[last,:,2:],olduv[r,:,2:]),("Original bottom UV corners moved",r)
        exact_corners+=36*4
    # Independent per-face chart interpolation: chart seams are never averaged.
    uvmax=0.
    for nr in range(87):
        source_r=nr if nr<18 else 18+(nr-18)//3
        a=0. if nr<18 else ((nr-18)%3)/3
        b=1. if nr<18 else a+1/3
        chart=olduv[source_r]
        expected=np.stack([(1-a)*chart[:,0]+a*chart[:,3],
            (1-a)*chart[:,1]+a*chart[:,2],(1-b)*chart[:,1]+b*chart[:,2],
            (1-b)*chart[:,0]+b*chart[:,3]],axis=1)
        uvmax=max(uvmax,float(np.max(np.abs(newuv[nr]-expected))))
    assert uvmax<1e-14
    assert fit["rows"]==88 and fit["columns"]==37 and fit["upper_intervals"]==18
    return mapped,{"original1554_rest_knots_exact":1554,"original_sewn_rest_positions_exact":8,
        "original_per_face_uv_corners_exact":exact_corners,"interpolated_uv_max_error":uvmax,
        "fixed_oriented_triangle_sha256":TRI_SHA}

def load_authorities():
    before={p:sha(p) for p in FROZEN};assert before==FROZEN,("Frozen authority changed",before)
    data=arrays(INPUT/"input.npz");old_input=arrays(OLD_INPUT)
    fit=json.loads((INPUT/"fit.json").read_text())
    gate=json.loads((INPUT/"exact_gate.json").read_text());assert gate["status"]=="PASS"
    assert gate["input_sha256"]==FROZEN[str(INPUT/"input.npz")]
    mapped,proof=validate_rest_and_uv(data,old_input,fit)
    binding=arrays(TRIAL/"pin_binding.npz");ob=arrays(OLD/"pin_binding.npz");rb=arrays(R36/"pin_binding.npz")
    for key in ("bound","targets","transforms"):
        assert np.array_equal(binding[key],ob[key]) and np.array_equal(binding[key],rb[key]),("Sewn/rig binding changed",key)
    assert np.array_equal(binding["positions"],data["positions"])
    assert np.array_equal(binding["pins"],data["pins"])
    setup=json.loads((TRIAL/"setup.json").read_text());assert setup["recipe_sha256"]==RECIPE_SHA
    assert setup["physical_grid"]==[88,37] and setup["physical_lower_intervals"]==69
    assert setup["input_sha256"]==FROZEN[str(INPUT/"input.npz")]
    assert setup["source_sha256"]=="5cb2f6f0f20a20b11ae9daa0dc6070066196f43e35075b64737ecedd3a760fe4"
    assert setup["wind"]=={"strength":2,"noise":0,"flow":0,"direction":[0,1,0]}
    for key,value in {"mass":2.6825/3256,"air_damping":1554/3256,"tension_stiffness":22.,
        "compression_stiffness":22.,"shear_stiffness":22.,"bending_stiffness":.006,
        "tension_damping":3.,"compression_damping":3.,"shear_damping":3.,"bending_damping":.1,
        "pin_stiffness":1.}.items():
        assert np.isclose(setup["physical_controls"][key],value,rtol=1e-6,atol=1e-9),("Unexpected physical control",key)
    original_r=np.arange(1554)//37;original_c=np.arange(1554)%37
    r36map=np.where(original_r<=18,2*original_r,original_r+18)*73+2*original_c
    assert np.array_equal(rb["positions"][r36map],old_input["positions"])
    proof.update(sewn_targets_all121_exact=True,spine_transforms_all121_exact=True,
        nominal_aggregate_drag=float(3256*.01*setup["physical_controls"]["air_damping"]))
    return {"input":data,"binding":binding,"setup":setup,"old_input":old_input,
        "old_raw":arrays(OLD/"native_samples.npz"),"r36_raw":arrays(R36/"native_samples.npz"),
        "uniform_map":mapped,"r36_map":r36map,"proof":proof,"authority_before":before}

def validate_native(raw,authorities):
    p=raw["positions"]
    assert p.ndim==3 and p.shape[1:]==(3256,3) and np.isfinite(p).all()
    assert raw["triangles"].shape==(6264,3) and triangle_sha(raw["triangles"])==TRI_SHA
    assert raw["triangle_connectivity_sha256"].shape==(len(p),)
    assert np.all(raw["triangle_connectivity_sha256"]==TRI_SHA)
    assert np.array_equal(raw["triangle_frames"],np.arange(len(p)))
    if "frames" in raw:assert np.array_equal(raw["frames"],np.arange(len(p)))
    else:assert int(raw["frame"])==len(p)-1
    if "pins" in raw:assert np.array_equal(raw["pins"],authorities["input"]["pins"])
    if "faces" in raw:assert np.array_equal(raw["faces"],authorities["input"]["faces"])
    targets=authorities["binding"]["targets"][np.arange(len(p))%120]
    pinerror=float(np.linalg.norm(p[:,authorities["input"]["pins"]]-targets,axis=2).max())
    assert pinerror<1e-6
    return pinerror

def stable_checkpoint(path):
    attempts=[]
    for attempt in range(3):
        try:
            before=sha(path);payload=Path(path).read_bytes();middle=hashlib.sha256(payload).hexdigest()
            with np.load(io.BytesIO(payload),allow_pickle=False) as archive:raw={k:archive[k] for k in archive.files}
            after=sha(path);assert before==middle==after,"Checkpoint changed while reading"
            attempts.append({"attempt":attempt+1,"before_sha256":before,"in_memory_sha256":middle,
                             "after_sha256":after,"stable":True})
            return raw,attempts
        except Exception as error:attempts.append({"attempt":attempt+1,"stable":False,"error":repr(error)})
    raise RuntimeError(("No stable checkpoint in three bounded attempts",attempts))

def compensate(p,binding):
    T=binding["transforms"];inv=np.linalg.inv(T[np.arange(len(p))%120])
    local=np.einsum("fij,fvj->fvi",inv[:,:3,:3],p)+inv[:,None,:3,3]
    return np.einsum("ij,fvj->fvi",T[0,:3,:3],local)+T[0,:3,3]

def world_metrics(p):
    z=p[:,:,2];c=z.mean(axis=1);v=(z[2:]-z[:-2])*30;a=(z[2:]-2*z[1:-1]+z[:-2])*3600
    cv=(c[2:]-c[:-2])*30;ca=(c[2:]-2*c[1:-1]+c[:-2])*3600
    return {"vertex_vertical_p2p_mm":describe(np.ptp(z,axis=0)*1000),
        "vertex_abs_vertical_speed_m_s":describe(np.abs(v)),
        "vertex_abs_vertical_acceleration_m_s2":describe(np.abs(a)),
        "centroid_vertical_p2p_mm":float(np.ptp(c)*1000),
        "centroid_vertical_net_change_mm":float((c[-1]-c[0])*1000),
        "centroid_abs_vertical_speed_m_s":describe(np.abs(cv)),
        "centroid_abs_vertical_acceleration_m_s2":describe(np.abs(ca))}

def window_report(raw,authorities,start,end):
    p=raw["positions"];assert end<len(p) and end-start>=2
    binding=authorities["binding"]
    # Preserve actual absolute clock when compensating, then select its window.
    q=compensate(p[:end+1],binding)
    oldr=np.arange(1554)//37;mask=np.ones(1554,dtype=bool);mask[authorities["old_input"]["pins"]]=False
    groups={"all_original1554_unpinned":np.flatnonzero(mask),
        "lower_original_rows19_41":np.flatnonzero(oldr>=19),
        "hem_original_rows37_41":np.flatnonzero(oldr>=37)}
    models={"uniform3256":(p,q,authorities["uniform_map"])}
    unavailable={}
    for label,key,mapkey in (("old1554","old_raw",None),("r36_4380","r36_raw","r36_map")):
        ref=authorities[key]["positions"]
        if end>=len(ref):unavailable[label]=f"No actual raw frame{end}; recorded0..{len(ref)-1}. No extrapolation/repeated cycle."
        else:models[label]=(ref,compensate(ref[:end+1],binding),np.arange(1554) if mapkey is None else authorities[mapkey])
    corresponding={}
    for name,ids in groups.items():
        corresponding[name]={}
        for label,(world,relative,mapping) in models.items():
            indices=mapping[ids]
            corresponding[name][label]={"world":world_metrics(world[start:end+1,indices]),
                "body_relative":region_metrics(relative[start:end+1],indices,60),"matched_material_points":len(ids)}
    row=np.arange(3256)//37
    free=np.ones(3256,dtype=bool);free[authorities["input"]["pins"]]=False
    fullgroups={"all_unpinned":np.flatnonzero(free),"upper_rows0_18":np.flatnonzero(free&(row<=18)),
        "lower_rows19_87":np.flatnonzero(row>=19),"hem_rows75_87":np.flatnonzero(row>=75)}
    full={name:{"world":world_metrics(p[start:end+1,ids]),"body_relative":region_metrics(q[start:end+1],ids,60)}
        for name,ids in fullgroups.items()}
    seam=np.linalg.norm(p[end]-p[start],axis=1) if end-start==120 else None
    return {"frames":[start,end],"matched_original_material_points":corresponding,
        "references_unavailable":unavailable,"full_new_topology_regions":full,
        "separate_actual_wrap":None if seam is None else {"max_gap_mm":float(seam.max()*1000),
            "rms_gap_mm":float(np.sqrt(np.mean(seam**2))*1000),"implied_jump_max_m_s":float(seam.max()*60)},
        "coverage":"World/body-relative actual sequential samples; no wrap in derivatives. Matched originals avoid vertex-count bias; full topology separately marked."}

def compact(report):
    values={}
    for region,models in report["matched_original_material_points"].items():
        values[region]={label:{"world_median_vertical_p2p_mm":m["world"]["vertex_vertical_p2p_mm"]["median"],
            "world_p95_vertical_speed_m_s":m["world"]["vertex_abs_vertical_speed_m_s"]["p95"],
            "world_centroid_vertical_p2p_mm":m["world"]["centroid_vertical_p2p_mm"],
            "relative_median_vertical_p2p_mm":m["body_relative"]["axes"]["vertical_z"]["native_p2p_mm"]["median"],
            "relative_median_foreaft_p2p_mm":m["body_relative"]["axes"]["fore_aft_y"]["native_p2p_mm"]["median"]}
            for label,m in models.items()}
    return {"frames":report["frames"],"matched":values,"unavailable":report["references_unavailable"],
            "wrap":report["separate_actual_wrap"]}
