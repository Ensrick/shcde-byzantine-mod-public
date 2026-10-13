"""Extract immutable actual source/decoded/crop review sheets; no rendering or source changes."""
from datetime import datetime, timezone
from pathlib import Path
import json
import sys
import numpy as np
from PIL import Image, ImageDraw
sys.path.insert(0, str(Path(__file__).resolve().parent))
import media_common as c
from video_io import decode, frame_error, validate_errors
import pixel_guard

OUT = c.BANK_ROOT / 'complete_pixel_review_uniform_v1'
media_path, overview_path = c.OUT / 'MEDIA.json', c.OUT / 'OVERVIEW.json'
media, overview = c.read_json(media_path), c.read_json(overview_path)
freeze = c.read_json(c.OWN / 'FREEZE.json')
c.require(c.recipe_hashes() == freeze['production_recipes'] == media['recipes'], 'Frozen recipes changed')
c.require(c.sha(c.OWN / 'compare_side.py') == freeze['comparison_recipe']['sha256'], 'Frozen comparator changed')
c.verify_inputs(media['native_inputs'])
c.check_executables()
c.check_package_runtime()
c.require(not OUT.exists(), 'Preserve previous review extraction; use a separately named helper/bank')
OUT.mkdir(parents=True)
package = c.read_json(c.OUT / 'PACKAGE_INTENT.json')
bank = Path(package['bank'])
c.require(bank.resolve().parent == c.BANK_ROOT.resolve(), 'Source bank outside owned media root')
records, sources = {}, {}


def save_sheet(im, name):
    path = OUT / name
    c.require(not path.exists(), 'Never overwrite review sheet')
    im.save(path, quality=90, optimize=True)
    im.close()
    c.require(path.stat().st_size < c.MAX_BYTES, 'Review sheet exceeds 5 MB limit')
    records[name] = {'sha256': c.sha(path), 'bytes': path.stat().st_size}


for view in c.VIEWS:
    video = c.OUT / (view + '_walk.mp4')
    c.require(c.sha(video) == media['files'][video.name], 'Actual video changed')
    source_folder = bank / ('review__' + view)
    render_path = source_folder / 'render.json'
    source = c.read_json(render_path)
    c.validate_manifest(source, view)
    c.require(c.sha(render_path) == package['render_receipts'][view], 'Source render receipt changed')
    errors, frame_inputs = [], []
    for index, decoded in enumerate(decode(video, c.SIZE)):
        png = source_folder / (view + '_walk') / f'{index:03d}.png'
        c.require(c.sha(png) == source['frames'][png.name], 'Source PNG changed')
        c.validate_png(png, source['source'], view, c.FRAMES[index], c.SIZE, source['cycles_samples'])
        pixel_guard.uint8_rgb(decoded)
        with Image.open(png) as image:
            original = np.asarray(image.convert('RGB'), np.uint8)
        pixel_guard.uint8_rgb(original)
        errors.append(frame_error(decoded, original))
        frame_inputs.append({'index': index, 'saved_scene_frame': c.FRAMES[index],
                             'actual_raw_frame': source['native_review_frames'][0] + c.FRAMES[index] - 240,
                             'png_sha256': c.sha(png)})
        if index % 20 == 0:
            pair_width, height = c.SIZE[0] * 2, c.SIZE[1]
            pairs = Image.new('RGB', (pair_width * 5, (height + 20) * 4), (42, 42, 42))
            pair_draw = ImageDraw.Draw(pairs)
            # Fixed actual decoded crop contains helmet, neckline, shoulders,
            # clasp and upper torso. No alteration of source assets.
            crop_box = (60, 40, 420, 300)
            crop_width, crop_height = 360, 260
            neck = Image.new('RGB', (crop_width * 5, (crop_height + 20) * 4), (42, 42, 42))
            neck_draw = ImageDraw.Draw(neck)
        cell = index % 20
        x, y = cell % 5 * pair_width, cell // 5 * (height + 20)
        pairs.paste(Image.fromarray(original), (x, y))
        pairs.paste(Image.fromarray(decoded), (x + c.SIZE[0], y))
        pair_draw.text((x + 5, y + height + 2), f'PNG left / MP4 right; actor{c.FRAMES[index]}; video{index}', fill='white')
        cx, cy = cell % 5 * crop_width, cell // 5 * (crop_height + 20)
        with Image.fromarray(decoded) as frame:
            neck.paste(frame.crop(crop_box), (cx, cy))
        neck_draw.text((cx + 5, cy + crop_height + 2), f'Decoded{index}; actor{c.FRAMES[index]}', fill='white')
        if index % 20 == 19:
            save_sheet(pairs, f'actual_pairs_{view}_{index // 20 + 1}.jpg')
            save_sheet(neck, f'neck_{view}_{index // 20 + 1}.jpg')
    sources[view] = {'video': str(video), 'video_sha256': c.sha(video),
                     'source_render_sha256': c.sha(render_path), 'frames': frame_inputs,
                     'transport': validate_errors(errors, view), 'neck_crop_box': list(crop_box)}
    print('Actual PNG+decoded and neck review sheets complete', view, flush=True)

overview_video = c.OUT / 'all_angles_walk.mp4'
c.require(c.sha(overview_video) == overview['output']['sha256'], 'Actual overview changed')
ow, oh = c.SIZE[0] * 2, c.SIZE[1] * 2
for index, decoded in enumerate(decode(overview_video, (ow, oh))):
    if index % 20 == 0:
        sheet = Image.new('RGB', (ow * 5, (oh + 20) * 4), (42, 42, 42))
        draw = ImageDraw.Draw(sheet)
    for row in range(2):
        for column in range(2):
            pixel_guard.uint8_rgb(decoded[row * c.SIZE[1]:(row + 1) * c.SIZE[1],
                                          column * c.SIZE[0]:(column + 1) * c.SIZE[0]])
    cell = index % 20
    x, y = cell % 5 * ow, cell // 5 * (oh + 20)
    sheet.paste(Image.fromarray(decoded), (x, y))
    draw.text((x + 5, y + oh + 2), f'Actual overview{index}; actor{c.FRAMES[index]}', fill='white')
    if index % 20 == 19:
        save_sheet(sheet, f'overview_frames_{index // 20 + 1}.jpg')
    if index in (0, 30, 59):
        save_sheet(Image.fromarray(decoded), f'overview_frame_{index:03d}.jpg')
comparison_path = c.OUT / 'SIDE_COMPARISON.json'
comparison = c.read_json(comparison_path)
comparison_video = c.OUT / 'R36_R37_side_comparison.mp4'
c.require(c.sha(comparison_video) == comparison['output']['sha256'], 'Actual comparison changed')
for name, digest in comparison['sheets'].items():
    c.require(c.sha(c.OUT / name) == digest, 'Actual comparison sheet changed')
c.verify_inputs(media['native_inputs'])
c.require(c.sha(media_path) == overview['source_media_sha256'], 'MEDIA changed during extraction')
result = {
    'status': 'ACTUAL FRAME EXTRACTION COMPLETE; VISUAL REVIEW PENDING',
    'created_utc': datetime.now(timezone.utc).isoformat(), 'recipe_sha256': c.sha(Path(__file__)),
    'candidate_sha256': media['native_sha256'], 'freeze_sha256': c.sha(c.OWN / 'FREEZE.json'),
    'source_media': {'path': str(media_path), 'sha256': c.sha(media_path)},
    'source_overview': {'path': str(overview_path), 'sha256': c.sha(overview_path)},
    'source_comparison': {'path': str(comparison_path), 'sha256': c.sha(comparison_path)},
    'source_components': sources, 'sheets': records,
    'actual_source_png_frames': 240, 'actual_decoded_component_frames': 240,
    'actual_neck_crops': 240, 'actual_overview_frames': 60,
    'comparison_sheets_in_original_delivery': comparison['sheets'],
    'native_saves': 0, 'renders': 0,
    'scope': 'Read-only verified actual source PNGs and decoded MP4s; paired contact sheets, fixed neckline crops and complete overview sheets. No raster asset retouch, interpolation or altered timing.',
    'limits': 'Extraction/pixel guards and image hashes do not establish natural cloth motion, continuous contact, self-contact, player playback or author acceptance. Contact-sheet display may be downscaled. Original48.217826mm native loop reset remains OPEN.',
}
c.write_new_json(OUT / 'EXTRACTION_RECEIPT.json', result)
print('ACTUAL EXTRACTION COMPLETE', c.sha(OUT / 'EXTRACTION_RECEIPT.json'), flush=True)
