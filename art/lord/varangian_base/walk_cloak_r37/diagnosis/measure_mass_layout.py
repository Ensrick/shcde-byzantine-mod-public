"""Describe current solver mass versus fitted triangle area, without modifying it."""
import json
import sys
from pathlib import Path

import numpy as np

from measure_bounce import EXPECTED, R36, describe, sha

out = Path(sys.argv[1]);assert not out.exists()
assert sha(R36/"native_samples.npz") == EXPECTED["native_samples.npz"]
assert sha(R36/"setup.json") == EXPECTED["setup.json"]
binding = np.load(R36/"pin_binding.npz")
raw = np.load(R36/"native_samples.npz")
setup = json.loads((R36/"setup.json").read_text())
p = binding["positions"];t=raw["triangles"]
assert p.shape == (4380,3) and t.shape == (8496,3)
area = np.linalg.norm(np.cross(p[t[:,1]]-p[t[:,0]],p[t[:,2]]-p[t[:,0]]),axis=1)/2
per_vertex_area = np.zeros(len(p))
np.add.at(per_vertex_area,t.ravel(),np.repeat(area/3,3))
assert np.all(per_vertex_area > 0)
rows = np.arange(len(p))//73
result={"status":"DESCRIPTIVE_READ_ONLY; causal effect not tested",
    "recipe_sha256":sha(__file__),"source_samples_sha256":sha(R36/"native_samples.npz"),
    "pin_binding_sha256":sha(R36/"pin_binding.npz"),"rest_area_m2":float(area.sum()),
    "aggregate_vertex_mass_kg":setup["aggregate_vertex_mass_kg"],
    "mass_per_vertex_kg":setup["mass_per_vertex_kg"],
    "equivalent_whole_density_kg_m2":float(setup["aggregate_vertex_mass_kg"]/area.sum()),
    "regions":{},
    "limit":"Solver mass coefficient per vertex, not calibrated garment density. Region areas allocate one third of each incident rest triangle to each vertex. Unequal spacing causes different density equivalents; no new physical mass distribution is applied.",
    "native_blender_jobs_run":0,"native_asset_writes":0}
for name,mask in (("upper_rows_0_to_36",rows<=36),("lower_rows_37_to_59",rows>=37),
                  ("hem_rows_55_to_59",rows>=55)):
    region_area=per_vertex_area[mask].sum()
    mass=np.count_nonzero(mask)*setup["mass_per_vertex_kg"]
    result["regions"][name]={"vertices":int(np.count_nonzero(mask)),
        "allocated_rest_area_m2":float(region_area),"vertex_mass_sum_kg":float(mass),
        "equivalent_region_density_kg_m2":float(mass/region_area),
        "local_equivalent_density_kg_m2":describe(setup["mass_per_vertex_kg"]/per_vertex_area[mask])}
result["upper_lower_equivalent_density_ratio"]=(result["regions"]["upper_rows_0_to_36"]["equivalent_region_density_kg_m2"]/
    result["regions"]["lower_rows_37_to_59"]["equivalent_region_density_kg_m2"])
out.write_text(json.dumps(result,indent=2)+"\n")
print(json.dumps(result,indent=2))
