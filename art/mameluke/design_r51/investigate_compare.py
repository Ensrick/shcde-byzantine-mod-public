"""R51c: why the Mameluke gallop differs from the approved Cataphract canter (plain Python, read-only inputs).

Compares, per phase: rider pelvis, balls of the feet vs the R6 stirrup treads, greave/boot leg vertices vs the front
panel, horse gait (Torso2 height/pitch, fore-hoof reach), and the R53 pin partition. Inputs: investigate/*.npz
(investigate_cataphract.py, capture_fitted.py), capture npz files, the Cataphract's R53 caches (read only).
    py -3 art/mameluke/design_r51/investigate_compare.py  -> investigation.json
"""
import json, math
from pathlib import Path
import numpy as np
HERE = Path(__file__).resolve().parent
W = Path('D:/CodexArt/shcde-mameluke-design/design_r51'); D = W / 'investigate'
CW = Path('D:/CodexScratch/shcde-byzantine-mod/cataphract/canter_current_r53')
CH = Path(r'C:\Users\danjo\source\repos\shcde-byzantine-mod\art\cataphract\review\canter_current_r53')
F, H = 'Cataphract_R6_Front_Quarter_Armor', 'Cataphract_R7_Hind_Quarter_Armor'
cat, mam = np.load(D / 'cataphract_canter.npz'), np.load(D / 'mameluke_gallop.npz')
bones = json.loads((D / 'cataphract_canter_names.json').read_text())['horse_bones']
labels = np.load(W / 'rider_collider_labels.npz'); rl = json.loads((HERE / 'rider_labels.json').read_text())
src = list(rl['per_object']); k_boot = src.index('Cataphract_Varangian_Bracers_Greaves_Boots_R2')
boot_side = labels['side'][labels['object_index'] == k_boot]
boot_bone = labels['dominant_bone'][labels['object_index'] == k_boot]
fw = np.load(W / 'capture_fitted.npz')
R = lambda a: [round(float(x), 3) for x in a]


def treads(d):
    """Per phase and side: centre of the iron's lowest vertices (within 15 mm of its minimum z)."""
    comp = d['tack_component']; out = {'l': [], 'r': []}
    irons = {}
    for k in np.unique(comp):
        p = d['tack'][0][comp == k]
        if (comp == k).sum() == 20: irons['l' if p[:, 0].mean() > 0 else 'r'] = comp == k    # thigh_l is at +x
    for q in d['tack']:
        for s, sel in irons.items():
            p = q[sel]; low = p[p[:, 2] < p[:, 2].min() + .015]; out[s].append(low.mean(0))
    return {s: np.array(v) for s, v in out.items()}


def mind(a, b):
    return float(np.sqrt(((a[:, None, :] - b[None, :, :]) ** 2).sum(2)).min())


report = {}
for tag, d, front in (('cataphract_r53_canter', cat, np.load(CW / 'native_physics_loop.npz')[F]),
                      ('mameluke_r51_gallop', mam, np.load(W / 'native_physics_raw.npz')[F])):
    tr = treads(d); r = {}
    r['pelvis_mean'] = R(d['pelvis'].mean(0)); r['pelvis_z_range_mm'] = float(np.ptp(d['pelvis'][:, 2]) * 1000)
    for s in 'lr':
        off = d['ball_' + s] - tr[s]
        r[f'ball_{s}_minus_tread_mean_m'] = R(off.mean(0)); r[f'ball_{s}_to_tread_mm'] = [round(float(x) * 1000) for x in np.linalg.norm(off, axis=1)]
        r[f'ball_{s}_mean'] = R(d['ball_' + s].mean(0)); r[f'tread_{s}_mean'] = R(tr[s].mean(0))
        legs = boot_side == s
        r[f'boot_{s}_x_range'] = R([d['boots'][:, legs, 0].min(), d['boots'][:, legs, 0].max()])
        r[f'boot_{s}_to_front_panel_min_mm_per_phase'] = [round(mind(d['boots'][p][legs][::3], front[p]) * 1000) for p in range(32)]
    t2 = d['torso2']
    r['torso2_z_range_mm'] = float(np.ptp(t2[:, 2, 3]) * 1000)
    pitch = [math.degrees(math.atan2(m[2][1], m[1][1])) for m in t2]
    r['torso2_pitch_range_deg'] = round(float(np.ptp(pitch)), 1)
    heads = d['horse_heads']
    for b in ('FrontLowerLeg.L', 'FrontLowerLeg.R', 'BackLowerLeg.L', 'BackLowerLeg.R'):
        i = bones.index(b); r[f'{b}_y_range_m'] = R([heads[:, i, 1].min(), heads[:, i, 1].max()]); r[f'{b}_z_max_m'] = round(float(heads[:, i, 2].max()), 3)
    report[tag] = r

# R53 pin partition on the (identical) front/hind evaluated meshes, with the Mameluke-side original group weights.
part = {}
for tag, c0 in (('cataphract_r53', np.load(CW / 'capture.npz')), ('mameluke_r51', np.load(W / 'capture.npz'))):
    row = {}
    for n, g in ((F, 'R15_Upper_Armor_Attachment'), (H, 'Full_upper_barding')):
        a = n.split('_')[1]; z = c0['cloth_' + n][0][:, 2]
        elig = np.where(fw[f'w_{a}_{g}'] > .5)[0]; cut = float(np.quantile(z[elig], .5))
        pinned = elig[z[elig] >= cut]; band = elig[(z[elig] < cut) & (z[elig] > cut - .025)]
        fitted = fw[f'w_{a}_Full_upper_barding'] > .5
        neck = (sum(fw.get(f'w_{a}_{b}', 0) for b in ('Neck1', 'Neck2', 'Neck3', 'Head')) > .5)
        row[a] = {'vertices': int(len(z)), 'shrinkwrap_fitted_vertices': int(fitted.sum()), 'eligible_upper': int(len(elig)),
                  'pin_cutoff_z_m': round(cut, 4), 'pinned_w1': int(len(pinned)), 'band_w008': int(len(band)),
                  'fitted_but_simulated': int(fitted.sum() - np.isin(np.where(fitted)[0], pinned).sum()),
                  'neck_weighted_vertices': int(neck.sum()), 'neck_vertices_pinned': int(np.isin(np.where(neck)[0], pinned).sum()),
                  'neck_vertices_in_shrinkwrap_group': int((neck & fitted).sum())}
    part[tag] = row
report['pin_partition'] = part
(HERE / 'investigation.json').write_text(json.dumps(report, indent=1))
for k, v in report.items(): print(k, json.dumps(v))
