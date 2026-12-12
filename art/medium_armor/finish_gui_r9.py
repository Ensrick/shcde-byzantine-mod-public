"""R8 armor on actual native blank production buttons; local review only.

N017/N018 are unmodified empty raised/pressed buttons from UI-MasterAtlas.
The armor and its selection contour are custom; reference sword/mace pairs
in the comparison are unmodified game artwork. Production hover equals normal,
as declared for the native Blacksmith/Fletcher/Poleturner radio buttons.
"""
from pathlib import Path
import hashlib
import json
import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFilter
from finish_gui_r1 import finish_body, shadow, panel, FONT, SMALL, BG

HERE = Path(__file__).resolve().parent
REF = HERE / '_native/gui_reference'
LOCAL = HERE / '_native/gui_r9'
OUT = HERE / 'review/gui_r9'
SOURCE = HERE / 'review/gui_r8'
OUT.mkdir(parents=True, exist_ok=True)
LOCAL.mkdir(parents=True, exist_ok=True)


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def rgba(path):
    return Image.open(path).convert('RGBA')


def selected_model(body):
    # Thin warm-white core and soft gold glow, visually matched to N002/N004.
    # Use the garment alpha, never the blurred ground/drop-shadow alpha.
    alpha = body.getchannel('A')
    expanded = alpha.filter(ImageFilter.MaxFilter(3))
    rim = expanded.filter(ImageFilter.GaussianBlur(.25))
    glow = expanded.filter(ImageFilter.GaussianBlur(1.5))
    out = Image.new('RGBA', body.size, (255, 219, 128, 0))
    out.putalpha(glow)
    core = Image.new('RGBA', body.size, (255, 255, 230, 0))
    core.putalpha(rim)
    out.alpha_composite(core)
    out.alpha_composite(body)
    return out


def main():
    manifest = json.loads((REF / 'manifest.json').read_text())
    for kind in ['asset', 'xaml']:
        assert sha(Path(manifest[kind])) == manifest[kind+'_sha256']
    for record in manifest['sprites']:
        assert sha(REF / record['file']) == record['sha256']
    extra = json.loads((LOCAL / 'native_extra_receipt.json').read_text())
    for record in extra['sprites']:
        assert sha(LOCAL / record['file']) == record['sha256']

    before = {p.name: sha(p) for p in SOURCE.glob('*.png')}
    raw = rgba(SOURCE / 'quarter_raw.png')
    model = finish_body(raw.resize((100, 100), Image.Resampling.LANCZOS),
                        midtone_gamma=1, saturation=1, sharp_amount=.65)
    normal = shadow(model)
    normal.alpha_composite(model)
    assert np.array_equal(np.asarray(normal), np.asarray(rgba(SOURCE / 'medium_armor_normal.png')))
    frames = {'normal': rgba(LOCAL / 'UI-Buttons_N017.png'),
              'selected': rgba(LOCAL / 'UI-Buttons_N018.png')}
    medium = {'normal': normal, 'hover': normal, 'selected': selected_model(model)}
    heavy_model = rgba(REF / 'UISprites_I041.png')
    # Heavy's native inventory PNG contains its shadow. Remove faint alpha from
    # the contour input only; preserve the original native foreground image.
    heavy_contour = heavy_model.copy()
    heavy_contour.putalpha(heavy_model.getchannel('A').point(lambda v: 0 if v < 96 else v))
    heavy_selected = selected_model(heavy_contour)
    heavy_selected.alpha_composite(heavy_model)
    heavy = {'normal': heavy_model, 'hover': heavy_model, 'selected': heavy_selected}
    records = []
    for name, states in [('medium', medium), ('heavy', heavy)]:
        for state, body in states.items():
            frame = frames['selected' if state == 'selected' else 'normal'].copy()
            frame.alpha_composite(body, (7, 7))
            path = LOCAL / f'{name}_button_{state}.png'
            frame.save(path)
            records.append({'file': str(path.relative_to(HERE)), 'sha256': sha(path), 'size': list(frame.size)})
        assert sha(LOCAL / f'{name}_button_normal.png') == sha(LOCAL / f'{name}_button_hover.png')
    # Standalone inventory hover remains the existing inventory convention;
    # only production radio controls use identical normal/hover artwork.
    for state in ['normal', 'hover']:
        rgba(SOURCE / f'medium_armor_{state}.png').save(LOCAL / f'medium_armor_{state}.png')
    medium['selected'].save(LOCAL / 'medium_armor_selected.png')

    sheet = Image.new('RGB', (960, 750), BG[:3])
    d = ImageDraw.Draw(sheet)
    d.text((20, 16), 'Actual game buttons and revised Medium armor', font=FONT, fill='white')
    items = [('Native sword', REF/'UI-Buttons_N001.png', REF/'UI-Buttons_N002.png'),
             ('Native mace', REF/'UI-Buttons_N003.png', REF/'UI-Buttons_N004.png'),
             ('Medium armor - custom', LOCAL/'medium_button_normal.png', LOCAL/'medium_button_selected.png')]
    for col, (label, normal_path, selected_path) in enumerate(items):
        x = 20 + col*320
        d.text((x, 53), label, font=FONT, fill='#eee5d3')
        for row, (state, path) in enumerate([('Normal / hover', normal_path), ('Selected / pressed', selected_path)]):
            y = 90 + row*295
            d.text((x, y), state, font=SMALL, fill='#ddd0bb')
            im = rgba(path)
            sheet.paste(panel(im, 2), (x, y+26))
            sheet.paste(panel(im.resize((57, 57), Image.Resampling.LANCZOS)), (x+241, y+185))
    d.text((20, 702), 'Large views: 4x GUI size. Small views: native 57px. Sword/mace artwork is unmodified.', font=SMALL, fill='#ddd0bb')
    d.text((20, 724), 'Medium uses the game\'s empty button frames. Custom outline matched to the native examples. Preview only.', font=SMALL, fill='#ddd0bb')
    sheet.save(LOCAL / 'native_comparison.png')

    sheet = Image.new('RGB', (760, 410), BG[:3])
    d = ImageDraw.Draw(sheet)
    for i, state in enumerate(['normal', 'hover', 'selected']):
        im = rgba(LOCAL / f'medium_button_{state}.png')
        sheet.paste(panel(im, 2), (20+i*250, 45))
        d.text((20+i*250, 14), state.title(), font=FONT, fill='white')
        sheet.paste(panel(im.resize((57, 57), Image.Resampling.LANCZOS)), (105+i*250, 300))
    d.text((20, 380), 'Native empty frames; normal = hover; selected uses a pale outline and soft glow.', font=SMALL, fill='#ddd0bb')
    sheet.save(LOCAL / 'button_states.png')

    assert before == {p.name: sha(p) for p in SOURCE.glob('*.png')}
    receipt = {
        'status': 'R9 native button correction; awaiting author review; not installed',
        'model_source': 'review/gui_r8/quarter_raw.png', 'model_source_sha256': sha(SOURCE/'quarter_raw.png'),
        'protected_model': 'R8 chest only, 95% projected extent, centered; FOV 90, elevation 6, turn 30',
        'source_render_preserved': True, 'normal_armor_pixels_equal_r8': True,
        'native_background': 'Unmodified N017 raised and N018 selected/pressed blank images from current UI-MasterAtlas',
        'native_source_hashes_verified': True,
        'production_hover': 'Identical to normal, matching native production radio controls',
        'selection': 'Custom thin warm-white silhouette with soft gold glow, visually matched to N002/N004; body RGB unchanged',
        'standalone_inventory_hover': 'Preserved R8 inventory hover; a separate native control convention',
        'reference_art': 'Comparison sword N001/N002 and mace N003/N004 are unmodified game crops',
        'preview': '_native/gui_r9/native_comparison.png', 'outputs': records, 'installed': False
    }
    (HERE / 'gui_r9_icon_receipt.json').write_text(json.dumps(receipt, indent=2))
    print('R9 preview ready. Original R8 normal armor pixels preserved; native blank buttons verified; normal = hover.')


if __name__ == '__main__':
    main()
