"""Read-only R36 cape motion diagnosis; never changes native samples or Blender.

The residual is expressed in the frame-0 world axes after removing the complete
protected spine_03 rigid transform. Derivatives are non-periodic finite
differences on genuine sequential samples; the loop boundary is separate.
"""
from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

import numpy as np

R36 = Path("C:/CodexArtBackups/lord-varangian/walk_cloak_r36/native_bilinear_fixed_v1")
EXPECTED = {
    "native_samples.npz": "29bf992064b16416427238a40facb7e247a95aecc9af14501cd4d1a6b961d3f5",
    "setup.json": "5cdb715e56bb68bc0df9fe6fc2de7d6ffbb5a9077a7672181140e2300759d47e",
    "Lord_R36_Cloaked_Walk.blend": "fb749b778d48cf8c948c6b1c5685f78acd9d6e4d88e246431b157098a6faef7f",
}


def sha(path):
    with Path(path).open("rb") as stream:
        h = hashlib.file_digest(stream, "sha256")
    return h.hexdigest()


def describe(values):
    values = np.asarray(values)
    return {"mean": float(values.mean()), "median": float(np.median(values)),
            "p95": float(np.quantile(values, .95)), "max": float(values.max())}


def region_metrics(q, ids, fps):
    p = q[:, ids, :]
    t = np.arange(len(p), dtype=float) / fps
    centered = p - p.mean(axis=0)
    tc = t - t.mean()
    slopes = np.einsum("f,fva->va", tc, centered) / np.dot(tc, tc)
    # Analysis-only trend subtraction, never a derived native/replay asset.
    detrended = centered - tc[:, None, None] * slopes[None, :, :]
    v = (p[2:] - p[:-2]) * (fps / 2)
    acc = (p[2:] - 2*p[1:-1] + p[:-2]) * fps**2
    centroid = p.mean(axis=1)
    result = {"vertex_count": len(ids), "axes": {}}
    for k, name in enumerate(("side_x", "fore_aft_y", "vertical_z")):
        result["axes"][name] = {
            "native_p2p_mm": describe(np.ptp(p[:, :, k], axis=0) * 1000),
            "net_change_mm": describe(np.abs(p[-1, :, k] - p[0, :, k]) * 1000),
            "detrended_oscillation_p2p_mm": describe(np.ptp(detrended[:, :, k], axis=0) * 1000),
            "detrended_oscillation_rms_mm": describe(np.sqrt(np.mean(detrended[:, :, k]**2, axis=0)) * 1000),
            "centroid_p2p_mm": float(np.ptp(centroid[:, k]) * 1000),
            "centroid_net_change_mm": float((centroid[-1, k]-centroid[0, k]) * 1000),
            "velocity_abs_m_s": describe(np.abs(v[:, :, k])),
            "acceleration_abs_m_s2": describe(np.abs(acc[:, :, k])),
        }
    result["speed_m_s"] = describe(np.linalg.norm(v, axis=2))
    result["acceleration_m_s2"] = describe(np.linalg.norm(acc, axis=2))
    if len(p) >= 400:
        # Hann-window spectrum for diagnosis only; no resampling or wrap.
        # Aggregate power per material point avoids cancellation at the centroid.
        f = np.fft.rfftfreq(len(p), d=1/fps)
        win = np.hanning(len(p))[:, None]
        spectra = {}
        for k, name in enumerate(("fore_aft_y", "vertical_z"), start=1):
            power = (np.abs(np.fft.rfft(detrended[:, :, k] * win, axis=0))**2).mean(axis=1)
            usable = f >= .25
            peak = np.flatnonzero(usable)[np.argmax(power[usable])]
            spectra[name] = {
                "peak_hz": float(f[peak]),
                "power_fraction_above_3hz": float(power[f > 3].sum()/power[usable].sum()),
                "frequency_resolution_hz": float(f[1]),
                "limit": "Windowed spectral descriptor; no identified natural frequency or causal material calibration.",
            }
        result["spectrum"] = spectra
    return result


def main(out):
    assert not out.exists(), "Refuse to overwrite diagnosis evidence"
    before = {name: sha(R36/name) for name in EXPECTED}
    assert before == EXPECTED, ("Native authority changed", before)
    binding_path = R36 / "pin_binding.npz"
    binding_sha = sha(binding_path)
    raw = np.load(R36 / "native_samples.npz")
    binding = np.load(binding_path)
    setup = json.loads((R36/"setup.json").read_text())
    p = raw["positions"]
    pins = raw["pins"]
    assert p.shape == (799, 4380, 3)
    assert np.array_equal(raw["frames"], np.arange(len(p)))
    assert np.array_equal(pins, binding["pins"])
    transforms = binding["transforms"]
    phase = np.arange(len(p)) % 120
    inv = np.linalg.inv(transforms[phase])
    local = np.einsum("fij,fvj->fvi", inv[:, :3, :3], p) + inv[:, None, :3, 3]
    fixed = np.einsum("ij,fvj->fvi", transforms[0, :3, :3], local) + transforms[0, :3, 3]
    pin_residual = float(np.max(np.linalg.norm(fixed[:, pins] - fixed[0, pins], axis=2)))
    assert pin_residual < 1e-6
    axes = transforms[:, :3, :3]
    orthogonality_error = float(np.max(np.abs(np.einsum("fji,fjk->fik", axes, axes)-np.eye(3))))
    assert orthogonality_error < 1e-6
    row = np.arange(4380)//73
    mask = np.ones(4380, dtype=bool)
    mask[pins] = False
    regions = {"all_unpinned": np.flatnonzero(mask),
               "upper_rows_0_to_36": np.flatnonzero(mask & (row <= 36)),
               "lower_rows_37_to_59": np.flatnonzero(mask & (row >= 37)),
               "hem_rows_55_to_59": np.flatnonzero(mask & (row >= 55)),
               "shoulder_rows_1_to_16": np.flatnonzero(mask & (row >= 1) & (row <= 16))}
    windows = {}
    for start, end in ((240,720),(480,600),(600,720)):
        windows[f"{start}_{end}"] = {
            name: region_metrics(fixed[start:end+1], ids, 60) for name, ids in regions.items()}
    seam = np.linalg.norm(fixed[720]-fixed[600], axis=1)
    speeds = np.linalg.norm(np.diff(fixed[600:721], axis=0)*60, axis=2)
    result = {
        "status": "READ_ONLY_MEASURED_BASELINE; author-rejected bounce, not a correction",
        "recipe_sha256": sha(__file__), "native_inputs": before,
        "pin_binding_sha256": binding_sha,
        "fps": 60, "coordinate_frame": "T0 @ inverse(Tphase) @ world_point; frame-0 world x,y,z",
        "subtraction_limit": "Removes complete rigid spine_03 translation/rotation. Other actual body deformation/contact remains as garment forcing.",
        "orthogonality_max_error": orthogonality_error,
        "attachment_compensation_error_m": pin_residual,
        "derivative_scope": "Central finite differences only on sequential interior samples; no periodic wrap or invented points.",
        "windows": windows,
        "separate_wrap": {"frame_start":600,"frame_end":720,
            "max_gap_mm": float(seam.max()*1000), "rms_gap_mm": float(np.sqrt(np.mean(seam**2))*1000),
            "implied_wrap_speed_max_m_s":float(seam.max()*60),
            "actual_consecutive_speed_m_s":describe(speeds),
            "limit":"Co-moving spine frame, exact loop boundary separately measured; not included in derivatives above."},
        "current_controls": {
            "mass_per_vertex_kg":setup["mass_per_vertex_kg"],
            "aggregate_vertex_mass_kg":setup["aggregate_vertex_mass_kg"],
            "structural_stiffness":22,"bending_stiffness":.006,
            "structural_damping":3,"bending_damping":.1,"air_damping":1,
            "wind":setup["wind"],"gravity_m_s2":[0,0,-9.81],
            "limit":"Uncalibrated native controls, not measured fabric mass/density."},
        "protected_inputs_after": {name:sha(R36/name) for name in EXPECTED},
        "binding_after_sha256":sha(binding_path),
        "native_blender_jobs_run":0,"native_asset_writes":0,
    }
    assert result["protected_inputs_after"] == before
    assert result["binding_after_sha256"] == binding_sha
    out.mkdir(parents=True)
    (out/"BOUNCE_METRICS.json").write_text(json.dumps(result, indent=2)+"\n")
    summaries = {}
    for region in regions:
        r = windows["600_720"][region]
        summaries[region] = {
            axis: {"median_p2p_mm":v["native_p2p_mm"]["median"],
                "p95_p2p_mm":v["native_p2p_mm"]["p95"],
                "median_detrended_p2p_mm":v["detrended_oscillation_p2p_mm"]["median"],
                "p95_accel_m_s2":v["acceleration_abs_m_s2"]["p95"]}
            for axis,v in r["axes"].items() if axis in ("fore_aft_y","vertical_z")}
    print(json.dumps({"metrics_sha256":sha(out/"BOUNCE_METRICS.json"),
        "regions_selected_window":summaries,"wrap":result["separate_wrap"],
        "compensation_error_m":pin_residual}, indent=2))


if __name__ == "__main__":
    main(Path(sys.argv[1]))
