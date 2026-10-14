"""Measure actual native component reconstruction, including encoded blend error."""
from pathlib import Path
import hashlib, json
import numpy as np
from PIL import Image, ImageDraw
from cpu_guard import bound_current_process
bound_current_process()
H = Path(__file__).resolve().parent; R = H.parents[3]; O = H / '_work/component_proof'
read = lambda p: json.loads(p.read_text(encoding='utf8'))
sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
rec = read(H / 'component_render_receipt.json')
for row in rec['rows']: assert sha(R / row['path']) == row['sha256']

def linear(x): return np.where(x <= .04045, x / 12.92, ((x + .055) / 1.055) ** 2.4)
def srgb(x): return np.where(x <= .0031308, x * 12.92, 1.055 * np.maximum(x, 0) ** (1 / 2.4) - .055)
def load(name, face): return np.asarray(Image.open(O / f'{name}_f{face}.png').convert('RGBA')).astype(float) / 255
def finish(rgb, a): return np.rint(np.clip(np.concatenate([rgb, a], axis=2), 0, 1) * 255).astype('uint8')
def opaque_comparison(a, b, alpha):
    diff = np.abs(a.astype(float) - b.astype(float))
    opaque = alpha[:, :, 0] >= 254 / 255
    return {'maximum_opaque_RGB_error': float(diff[:, :, :3][opaque].max()),
            'mean_opaque_RGB_error': float(diff[:, :, :3][opaque].mean()),
            'maximum_alpha_error': float(diff[:, :, 3].max())}
rows = []
sheet = Image.new('RGB', (177 * 5, 214 * 8), (52, 53, 57)); draw = ImageDraw.Draw(sheet)
for face in range(8):
    reference = load('reference', face); groups = [load(x, face) for x in ['core', 'horse', 'shield']]
    alpha = sum(x[:, :, 3:4] for x in groups)
    denom = np.maximum(alpha, 1 / 255)
    lin = srgb(sum(linear(x[:, :, :3]) * x[:, :, 3:4] for x in groups) / denom)
    encoded = sum(x[:, :, :3] * x[:, :, 3:4] for x in groups) / denom
    lin_png, encoded_png = finish(lin, alpha), finish(encoded, alpha)
    ref_png = np.rint(reference * 255).astype('uint8')
    Image.fromarray(lin_png).save(O / f'linear_reconstructed_f{face}.png')
    Image.fromarray(encoded_png).save(O / f'encoded_reconstructed_f{face}.png')
    old = np.asarray(Image.open(H / f'_work/raw/rest/rest_f{face}_p00.png').convert('RGBA'))
    bg = np.array([52, 53, 57], float) / 255
    ref_display = reference[:, :, :3] * reference[:, :, 3:4] + bg * (1 - reference[:, :, 3:4])
    lin_display = lin * np.clip(alpha, 0, 1) + bg * (1 - np.clip(alpha, 0, 1))
    encoded_display = encoded * np.clip(alpha, 0, 1) + bg * (1 - np.clip(alpha, 0, 1))
    used = reference[:, :, 3] > 0
    rows.append({'facing': face,
        'reference_against_completed_rest': opaque_comparison(ref_png, old, reference[:, :, 3:4]),
        'linear_reconstruction': opaque_comparison(lin_png, ref_png, reference[:, :, 3:4]),
        'encoded_reconstruction': opaque_comparison(encoded_png, ref_png, reference[:, :, 3:4]),
        'maximum_summed_alpha_error': float(np.abs(alpha - reference[:, :, 3:4]).max() * 255),
        'linear_on_background_max_RGB_error': float(np.abs(lin_display - ref_display)[used].max() * 255),
        'encoded_on_background_max_RGB_error': float(np.abs(encoded_display - ref_display)[used].max() * 255),
        'encoded_on_background_mean_RGB_error': float(np.abs(encoded_display - ref_display)[used].mean() * 255),
        'component_crop_areas': {name: (lambda b: (b[2] - b[0]) * (b[3] - b[1]) if b else 0)(Image.open(O / f'{name}_f{face}.png').getchannel('A').getbbox()) for name in ['core', 'horse', 'shield']}})
    # Source, linear assembly and the three actual native camera-ray groups.
    for col, (label, array) in enumerate([('reference', ref_png), ('linear assembly', lin_png), ('core', finish(groups[0][:, :, :3], groups[0][:, :, 3:4])), ('horse', finish(groups[1][:, :, :3], groups[1][:, :, 3:4])), ('shield', finish(groups[2][:, :, :3], groups[2][:, :, 3:4]))]):
        im = Image.fromarray(array).crop((106, 98, 283, 291)); x, y = col * 177, face * 214
        sheet.paste(im, (x, y + 20), im); draw.text((x + 3, y + 3), f'f{face} {label}', fill='white')
sheet.save(H / 'components_native_proof.jpg', quality=94)
record = {'status': 'PROPOSED export feasibility; inspect actual source/assembly; no game renderer, variant or full-action proof',
          'source_sha256': rec['source_sha256'], 'native_phases': [0], 'facings': 8, 'rows': rows,
          'method': 'Native 3D camera-ray holdouts preserve original transparent and secondary PBR branches. Both linear-light and encoded-RGB contribution sums measured against a fresh native full reference and prior rest pixels.',
          'remaining': 'Correct compositing alpha/blend/color-space in actual game, team/shadow mask composition, alternate appearances and full actions, bounded loading/lifecycle/identity tests. No in-game readiness or pixel equivalence claimed from this limited prototype.'}
(H / 'component_reconstruction.json').write_text(json.dumps(record, indent=2) + '\n', encoding='utf8')
print(json.dumps({'max_alpha': max(x['maximum_summed_alpha_error'] for x in rows),
    'max_opaque_linear_RGB': max(x['linear_reconstruction']['maximum_opaque_RGB_error'] for x in rows),
    'max_opaque_encoded_RGB': max(x['encoded_reconstruction']['maximum_opaque_RGB_error'] for x in rows),
    'max_encoded_display_RGB': max(x['encoded_on_background_max_RGB_error'] for x in rows)}, indent=2))
