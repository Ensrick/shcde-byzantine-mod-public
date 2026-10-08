"""Separate cloth shape change from rigid carrier movement; retain failed inputs."""
import argparse
import hashlib
import json
from pathlib import Path

import numpy as np

p = argparse.ArgumentParser()
p.add_argument('--samples', type=Path, required=True)
p.add_argument('--out', type=Path, required=True)
p.add_argument('--label', default='R29 rejected')
a = p.parse_args()
assert not a.out.exists(), 'Use a fresh report path; preserve prior diagnostic evidence'
data = np.load(a.samples)


def residuals(points):
    seed = points[0].astype(float)
    source = seed - seed.mean(axis=0)
    result = []
    for pose in points:
        target = pose.astype(float) - pose.mean(axis=0)
        u, _, vt = np.linalg.svd(source.T @ target)
        sign = np.eye(3)
        sign[-1, -1] = np.linalg.det(u @ vt)
        rotation = u @ sign @ vt
        result.append(target - source @ rotation)
    return np.array(result)


rows = {}
for role in ('shoulder mantle', 'back cape'):
    points = data[role+'::raw']
    weights = data[role+'::weights']
    fixed = data[role+'::fixed']
    assert points.shape[0] == 144 and fixed.any() and np.isfinite(points).all()
    remainder = residuals(points)
    rows[role] = dict(vertices=len(weights),fixed=int(fixed.sum()),
        genuinely_unpinned=int((weights == 0).sum()),minimum_goal=float(weights.min()),
        maximum_rigid_fit_rms_m=float(np.sqrt(np.mean(remainder**2, axis=(1,2))).max()),
        final12_world_rms_speed_m_s=float(np.sqrt(np.mean(np.sum(np.diff(points,axis=0)[-12:]**2,axis=2)))*24),
        maximum_nonrigid_vertex_departure_m=float(np.linalg.norm(remainder,axis=2).max()))

cape = data['back cape::raw'].reshape(144,33,41,3)
seam_z = cape[:,0,:,2].mean(axis=1)
hem_z = cape[:,-1,:,2].mean(axis=1)
row_distance = np.linalg.norm(np.diff(cape,axis=1),axis=3).sum(axis=1).mean(axis=1)
hang = [dict(frame=f,sewn_edge_mean_z_m=float(seam_z[f-1]),
             hem_mean_z_m=float(hem_z[f-1]),
             hem_drop_below_seam_m=float(seam_z[f-1]-hem_z[f-1]),
             mean_material_length_m=float(row_distance[f-1])) for f in (1,49,103,144)]

# An imposed carrier transform must not be counted as cloth deformation.
seed = data['back cape::raw'][0].astype(float)
rigid = []
for f in range(144):
    t = f / 143
    angle = t * 1.2
    rotation = np.array(((np.cos(angle),-np.sin(angle),0),(np.sin(angle),np.cos(angle),0),(0,0,1)))
    rigid.append(seed @ rotation + (t,0,t*.5))
error = float(np.abs(residuals(np.array(rigid))).max())
assert error < 1e-10
free_panel_gate = rows['back cape']['genuinely_unpinned'] > len(seed)//2
report = dict(samples_sha256=hashlib.sha256(a.samples.read_bytes()).hexdigest(),
    label=a.label,garments=rows,
    cape_hanging_samples=hang,
    seam_only_free_panel_gate=free_panel_gate,rigid_carrier_negative_control_max_error_m=error,
    limitations=['Rigid-fit shape change is not visible cloth quality or contact certification',
                 'First-frame shape includes inherited folds; moving carrier and nonrigid anchors remain separate'])
a.out.parent.mkdir(parents=True,exist_ok=True)
a.out.write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps(report),flush=True)
