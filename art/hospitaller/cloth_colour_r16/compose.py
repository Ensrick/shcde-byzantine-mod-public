"""Dark charcoal comparison with actual native RGB and source/mask protection."""
import argparse
import hashlib
import json
import shutil
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
PALETTE = HERE.parents[1]/'sentinel/review/team_palette_r64/native_palette.json'
BACKGROUND = (36, 40, 42, 255)
PAGE = (22, 25, 27)


def sha(path):
    with Path(path).open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def rgba(path):
    return np.array(Image.open(path).convert('RGBA'))


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--root', type=Path, required=True)
    p.add_argument('--cache', type=Path, required=True)
    p.add_argument('--out', type=Path, required=True)
    p.add_argument('--publish', type=Path, required=True)
    p.add_argument('--record', type=Path, required=True)
    a = p.parse_args()
    a.out.mkdir(parents=True, exist_ok=False)
    receipt = json.loads((a.root/'quiet_a/material.json').read_text())
    renders = json.loads((a.root/'views_a/render.json').read_text())
    old = json.loads((HERE.parent/'cloth_colour_r15/manifest.json').read_text())
    assert receipt['source_sha256'] == old['material_copies']['quiet']['candidate_sha256']
    assert renders['candidate_sha256'] == receipt['candidate_sha256'] == sha(receipt['candidate'])
    assert sha(receipt['source']) == receipt['source_sha256']
    assert receipt['saved_protection_exact'] and receipt['only_gain_socket_changed'] and receipt['original_materials_retained']
    assert len(renders['files']) == 40 and not receipt['live_physics']
    assert renders['palette_sha256'] == receipt['palette_sha256'] == sha(PALETTE)
    for output in renders['files']:
        assert sha(output['path']) == output['sha256']
    cache_receipt = json.loads((a.cache/'render.json').read_text())
    assert cache_receipt['source_sha256'] == receipt['source_sha256']
    for output in cache_receipt['files']:
        assert sha(output['path']) == output['sha256']
    colours = {c['index']: np.array(c['rgb']) for c in json.loads(PALETTE.read_text())['colours']}
    panels, metrics, cache_deltas = {}, [], []
    for state in ('clothed', 'bare'):
        for view in renders['views']:
            mask = rgba(a.root/f'views_a/after_{state}_mask_{view}.png')
            roles = rgba(a.root/f'views_a/after_{state}_roles_{view}.png')
            assert np.array_equal(mask, rgba(a.cache/f'after_red_{state}_mask_{view}.png'))
            assert np.array_equal(roles, rgba(a.cache/f'after_red_{state}_roles_{view}.png'))
            for variant in ('before', 'after'):
                neutral = rgba(a.root/f'views_a/{variant}_{state}_neutral_{view}.png')
                assert np.array_equal(neutral[:, :, 3], mask[:, :, 3])
                y, x = np.where(neutral[:, :, 3] > 8)
                assert len(x) > 300 and min(x.min(), y.min(), neutral.shape[1]-1-x.max(), neutral.shape[0]-1-y.max()) >= 4
                if variant == 'before':
                    cached = rgba(a.cache/f'after_red_{state}_neutral_{view}.png')
                    delta = int(np.abs(neutral.astype('int16')-cached.astype('int16')).max())
                    cache_deltas.append(dict(state=state, view=view, max_channel_delta=delta))
                    assert delta <= 2, 'Prior native cache lighting/pixels changed'
                tinted = neutral.copy()
                coverage = mask[:, :, :1]/255.
                tinted[:, :, :3] = np.rint(tinted[:, :, :3]*(1-coverage+coverage*colours[1])).clip(0, 255).astype('uint8')
                assert np.array_equal(tinted[mask[:, :, 0] == 0], neutral[mask[:, :, 0] == 0])
                canvas = Image.new('RGBA', Image.fromarray(tinted).size, BACKGROUND)
                canvas.alpha_composite(Image.fromarray(tinted))
                panels[variant, 1, state, view] = canvas.convert('RGB')
                if state == 'clothed':
                    stats = {}
                    for channel, role in enumerate(('coat', 'cloak', 'mantle')):
                        region = (roles[:, :, channel] > 240)&(neutral[:, :, 3] > 250)
                        measured = bool(region.sum() > 40)
                        stats[role] = dict(pixels=int(region.sum()), measured=measured,
                            mean_rgb=tinted[:, :, :3][region].mean(0).tolist() if measured else None)
                    metrics.append(dict(variant=variant, view=view, regions=stats))
            # Non-red profiles are unchanged. Reuse and verify the actual R15
            # native render, not a red render repainted with a new palette.
            for i in range(2, 9):
                profile = 'black' if i == 6 else 'blue'
                neutral = rgba(a.cache/f'after_{profile}_{state}_neutral_{view}.png')
                assert np.array_equal(neutral[:, :, 3], mask[:, :, 3])
                tinted = neutral.copy()
                tinted[:, :, :3] = np.rint(tinted[:, :, :3]*(1-coverage+coverage*colours[i])).clip(0, 255).astype('uint8')
                assert np.array_equal(tinted[mask[:, :, 0] == 0], neutral[mask[:, :, 0] == 0])
                canvas = Image.new('RGBA', Image.fromarray(tinted).size, BACKGROUND)
                canvas.alpha_composite(Image.fromarray(tinted))
                panels['after', i, state, view] = canvas.convert('RGB')
    changes = []
    for before in [m for m in metrics if m['variant'] == 'before']:
        after = next(m for m in metrics if m['variant'] == 'after' and m['view'] == before['view'])
        changes.append(dict(view=before['view'], mean_brightness_ratio={role:
            float(np.mean(after['regions'][role]['mean_rgb'])/np.mean(values['mean_rgb']))
            for role, values in before['regions'].items() if values['measured'] and after['regions'][role]['measured']}))
    coat = [c['mean_brightness_ratio']['coat'] for c in changes if 'coat' in c['mean_brightness_ratio']]
    assert len(coat) == 4 and all(1.02 < value < 1.10 for value in coat), 'Small actual red increase missing/out of bounds'
    title = ImageFont.truetype('C:/Windows/Fonts/arial.ttf', 25)
    label = ImageFont.truetype('C:/Windows/Fonts/arial.ttf', 18)
    published = []

    def publish(image, name):
        path, destination = a.out/name, a.publish/name
        assert not destination.exists(), 'Refuse published overwrite'
        image.save(path)
        shutil.copy2(path, destination)
        assert sha(path) == sha(destination) and Image.open(destination).size == image.size
        published.append(dict(path=str(path), published=str(destination), sha256=sha(path), dimensions=list(image.size)))

    def sheet(name, heading, cells, columns=4):
        image = Image.new('RGB', (columns*490, ((len(cells)+columns-1)//columns)*616+70), PAGE)
        draw = ImageDraw.Draw(image)
        draw.text((15, 12), heading, font=title, fill='#edf1f3')
        for j, (key, text) in enumerate(cells):
            x, y = (j%columns)*490+5, (j//columns)*616+60
            draw.text((x+5, y), text, font=label, fill='#d8e0e3')
            image.paste(panels[key], (x, y+25))
        publish(image, name)

    views = ('front', 'right', 'quarter', 'rear')
    sheet('Crusader_Cloth_Colour_R16_Dark_Comparison.png', 'Same lighting / R15 above / R16 slightly brighter red below',
        [((v, 1, 'clothed', view), ('R15' if v == 'before' else 'R16')+' / '+view.title())
            for v in ('before', 'after') for view in views])
    sheet('Crusader_Cloth_Colour_R16_Dark_Angles.png', 'R16 native red / cloak and mantle ON above, OFF below',
        [(('after', 1, state, view), state.title()+' / '+view.title()) for state in ('clothed', 'bare') for view in views])
    names = {1: 'Red', 2: 'Blue', 3: 'Orange', 4: 'Yellow', 5: 'Purple', 6: 'Black', 7: 'Cyan', 8: 'Green'}
    sheet('Crusader_Cloth_Colour_R16_Dark_Teams.png', 'Native team colours on charcoal / only red dye increased from R15',
        [(('after', i, 'clothed', view), names[i]+' / '+view.title()) for i in range(1, 9) for view in ('front', 'quarter')])
    strip = Image.new('RGB', (1000, 550), PAGE)
    draw = ImageDraw.Draw(strip)
    draw.text((15, 12), 'Game camera / 96px height and 4x / not exported sprites', font=title, fill='#edf1f3')
    for j, variant in enumerate(('before', 'after')):
        panel = panels[variant, 1, 'clothed', 'game']
        alpha = rgba(a.root/f'views_a/{variant}_clothed_neutral_game.png')[:, :, 3]
        y, x = np.where(alpha > 8)
        crop = panel.crop((x.min()-2, y.min()-2, x.max()+3, y.max()+3))
        small = crop.resize((round(crop.width*96/crop.height), 96), Image.Resampling.LANCZOS)
        base = 20+j*490
        draw.text((base, 65), 'R15' if variant == 'before' else 'R16', font=label, fill='#d8e0e3')
        strip.paste(small, (base, 105))
        strip.paste(small.resize((small.width*4, 384), Image.Resampling.NEAREST), (base+90, 105))
    publish(strip, 'Crusader_Cloth_Colour_R16_Dark_Readability.png')
    record = dict(issue='X-ORDERS-03', status='PROPOSED; author colour verdict pending', date='2026-10-10',
        request='Darker background and slightly brighter colour.', source_commit='7cfc5998ac',
        material=receipt, render_receipt_sha256=sha(a.root/'views_a/render.json'),
        render_files=renders['files'], native_renders=40, actual_rgb_profile_checks=renders['profile_checks'],
        preview_background=list(BACKGROUND[:3]), background_changes_lighting=False,
        comparison='Actual R15/R16 same saved pose, cameras and native lighting; ON/OFF.',
        masks_roles_alpha_exact=True, zero_mask_tint_exact=True, baseline_cache_deltas=cache_deltas,
        nonred='Unchanged R15 native shaders/profiles/renders, hash verified and recomposited on charcoal.',
        measured_regions=metrics, measured_changes=changes, media=published,
        evidence=[dict(path=str(path), sha256=sha(path)) for path in
            (a.root/'quiet_a/material.json', a.root/'quiet_a/bake.json', a.root/'views_a/render.json',
                a.cache/'render.json', HERE.parent/'cloth_colour_r15/manifest.json',
                HERE/'build.py', HERE/'render.py', HERE/'compose.py',
                a.root/'views_a.log', a.root.parent/'hospitaller-cloth-colour-r16-build-a.log')],
        action_scope='Quiet scene material proposal only; R15 inspection scene and old GIFs unchanged.',
        installation='NONE; no sprites/runtime/config/install/game/desktop',
        remaining=['Author colour verdict', 'All other actions/material combinations and export', 'Existing cloth/loop debt', 'Game acceptance'])
    a.record.write_text(json.dumps(record, indent=2)+'\n')
    (a.out/'media.json').write_text(json.dumps(record, indent=2)+'\n')
    print('R16 DARK REVIEW PUBLISHED', json.dumps(published), flush=True)
    print('ACTUAL SMALL RED CHANGE', json.dumps(changes), flush=True)


if __name__ == '__main__':
    main()
