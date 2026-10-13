"""Analysis-only decomposition of R36 motion into shared translation/residual.

No asset filtering: temporal variance of body-compensated material points is
split algebraically into the region centroid variance and point-relative
variance. This is not an eigensolver or proof of a physically rigid panel.
"""
import json
import sys
from pathlib import Path

import numpy as np

from measure_bounce import EXPECTED, R36, sha

out=Path(sys.argv[1]);assert not out.exists()
assert sha(R36/"native_samples.npz") == EXPECTED["native_samples.npz"]
assert sha(R36/"pin_binding.npz") == "a39973f8c3bc9dca41480f24ff35a3db8bd7a3395c9e54ce8994d7d8b88ae2a4"
raw=np.load(R36/"native_samples.npz")
binding=np.load(R36/"pin_binding.npz")
p=raw["positions"]
T=binding["transforms"]
inv=np.linalg.inv(T[np.arange(len(p))%120])
local=np.einsum("fij,fvj->fvi",inv[:,:3,:3],p)+inv[:,None,:3,3]
fixed=np.einsum("ij,fvj->fvi",T[0,:3,:3],local)+T[0,:3,3]
rows=np.arange(4380)//73
regions={"lower_rows_37_to_59":np.flatnonzero(rows>=37),
         "hem_rows_55_to_59":np.flatnonzero(rows>=55)}
result={"status":"READ_ONLY_VARIANCE_DESCRIPTOR; not identified physical eigenmode",
    "source_sha256":sha(R36/"native_samples.npz"),"recipe_sha256":sha(__file__),"windows":{},
    "method":"Equal-vertex temporal variance decomposed into region-centroid translation plus point-relative residual in protected spine-compensated frame.",
    "limit":"Coherent fraction includes ordinary shared translation; not proof the panel is rigid, and not a measured fabric mode. No signal is used to make an asset."}
for start,end in ((480,600),(600,720),(240,720)):
    result["windows"][f"{start}_{end}"]={}
    for name,ids in regions.items():
        q=fixed[start:end+1,ids]
        q=q-q.mean(axis=0)
        centroid=q.mean(axis=1)
        residual=q-centroid[:,None,:]
        item={}
        for axis,label in ((1,"fore_aft_y"),(2,"vertical_z")):
            total=float(np.mean(q[:,:,axis]**2))
            coherent=float(np.mean(centroid[:,axis]**2))
            remainder=float(np.mean(residual[:,:,axis]**2))
            assert abs(total-coherent-remainder)<1e-12
            item[label]={"total_variance_m2":total,"centroid_variance_m2":coherent,
                "relative_residual_variance_m2":remainder,
                "coherent_translation_fraction":coherent/total,
                "centroid_p2p_mm":float(np.ptp(centroid[:,axis])*1000)}
        result["windows"][f"{start}_{end}"][name]=item
out.write_text(json.dumps(result,indent=2)+"\n")
print(json.dumps({"sha256":sha(out),"selected_cycle":result["windows"]["600_720"]},indent=2))
