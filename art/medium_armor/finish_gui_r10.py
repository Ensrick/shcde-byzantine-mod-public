"""Shoulders restored: camera comparison using verified native button backgrounds."""
from pathlib import Path
import hashlib
import json
import numpy as np
from PIL import Image, ImageDraw
from finish_gui_r1 import finish_body, shadow, panel, FONT, SMALL, BG
from finish_gui_r9 import selected_model, rgba

HERE = Path(__file__).resolve().parent
OUT = HERE/'review/gui_r10'
LOCAL = HERE/'_native/gui_r10'
LOCAL.mkdir(parents=True, exist_ok=True)
REF = HERE/'_native/gui_reference'
FRAME = HERE/'_native/gui_r9'


def main():
    records = []
    for name in ['orthographic', 'normal_50mm', 'vertical_90']:
        raw_path = OUT/f'{name}_raw.png'
        raw = rgba(raw_path)
        box = raw.getchannel('A').getbbox()
        assert min(box[0], box[1], raw.width-box[2], raw.height-box[3])>=40
        model = finish_body(raw.resize((100, 100), Image.Resampling.LANCZOS),
                            midtone_gamma=1, saturation=1, sharp_amount=.65)
        normal = shadow(model)
        normal.alpha_composite(model)
        selected = selected_model(model)
        for state, body in [('normal', normal), ('hover', normal), ('selected', selected)]:
            body.save(OUT/f'{name}_{state}.png')
            frame = rgba(FRAME/('UI-Buttons_N018.png' if state=='selected' else 'UI-Buttons_N017.png'))
            frame.alpha_composite(body, (7, 7))
            frame.save(LOCAL/f'{name}_button_{state}.png')
        assert np.array_equal(np.asarray(rgba(LOCAL/f'{name}_button_normal.png')),
                              np.asarray(rgba(LOCAL/f'{name}_button_hover.png')))
        records.append({'view': name, 'raw_sha256': hashlib.sha256(raw_path.read_bytes()).hexdigest(),
                        'raw_alpha_bounds': box, 'full_canvas': True})

    sheet = Image.new('RGB', (1040, 755), BG[:3])
    d = ImageDraw.Draw(sheet)
    d.text((18, 14), 'Shoulders restored - camera comparison', font=FONT, fill='white')
    columns = [
        ('Original projection', 'Orthographic', LOCAL/'orthographic_button_normal.png', LOCAL/'orthographic_button_selected.png'),
        ('Normal perspective', '50 mm lens / 39.6 deg FOV', LOCAL/'normal_50mm_button_normal.png', LOCAL/'normal_50mm_button_selected.png'),
        ('90 deg vertical FOV', 'Also 90 deg horizontal', LOCAL/'vertical_90_button_normal.png', LOCAL/'vertical_90_button_selected.png'),
        ('Actual game reference', 'Native sword, unmodified', REF/'UI-Buttons_N001.png', REF/'UI-Buttons_N002.png')]
    for i, (title, detail, normal, selected) in enumerate(columns):
        x = 18+i*260
        d.text((x, 49), title, font=FONT, fill='#eee5d3')
        d.text((x, 75), detail, font=SMALL, fill='#ddd0bb')
        for y, label, path in [(107, 'Normal / hover', normal), (390, 'Selected / pressed', selected)]:
            d.text((x, y), label, font=SMALL, fill='#ddd0bb')
            im = rgba(path)
            sheet.paste(panel(im, 2), (x, y+25))
        for j, path in enumerate([normal, selected]):
            im = rgba(path).resize((57,57), Image.Resampling.LANCZOS)
            sheet.paste(panel(im), (x+50+j*74, 665))
    d.text((18, 735), 'Bottom pairs: native 57px size. All armor views centered, uncropped, 5% smaller. Native empty frames; custom armor outline. Preview only.', font=SMALL, fill='#ddd0bb')
    sheet.save(LOCAL/'camera_comparison.png')
    (HERE/'gui_r10_icon_receipt.json').write_text(json.dumps({
        'status': 'Shoulders restored and native button corrected; awaiting author review; not installed',
        'camera_variants': records, 'native_frames': ['UI-Buttons N017', 'UI-Buttons N018'],
        'native_reference': 'Unmodified UI-Buttons N001/N002 sword normal/selected',
        'normal_equals_hover': True, 'outline': 'R9 thin warm-white contour with soft gold glow',
        'model_canvas': [100,100], 'button_canvas': [114,114], 'native_display': [57,57],
        'image_crop': False, 'preview': '_native/gui_r10/camera_comparison.png', 'installed': False}, indent=2))
    print('R10 full-canvas camera comparison ready; native frames and radio hover behavior retained.')


if __name__=='__main__':
    main()
