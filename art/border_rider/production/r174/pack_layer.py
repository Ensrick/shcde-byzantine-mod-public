"""Verify one timed native layer and stream it into the original atlas layout."""

import argparse
from contextlib import ExitStack
import csv
from hashlib import sha256
import json
from pathlib import Path
import sys
from time import perf_counter
from zipfile import ZipFile

import numpy as np
from PIL import Image


HERE = Path(__file__).resolve().parent
BASE = HERE.parent / 'r164'
sys.path.insert(0, str(HERE.parent/'r171'))
from coat_finish import SharedShadow, hash_file, read_rgba
sys.path.insert(0, str(HERE.parent/'r173'))
from compact_lower import HEADER, layout as compact_layout, source_boxes


def key(row):
    return row['phase'], row['facing'], row['pass_name']


def verify_and_pack(run, output, shadow_path):
    started = perf_counter()
    pixels = run/'pixels'
    job = json.loads((run/'RUN.json').read_bytes())
    receipt = json.loads((pixels/'PROBE.json').read_bytes())
    action, axis, appearance = job['layer']
    if (job.get('worker_exit') != 0 or job['remaining_owned_processes'] or not job['job']['closeSucceeded']
            or receipt['schema'] != 'border-rider-timed-layer/1'
            or (action, axis, appearance) != (receipt['action'], receipt['axis'], receipt['key'])):
        raise ValueError('Require the exact closed Blender layer receipt')
    config = json.loads((BASE/'inputs.json').read_bytes())['config']
    catalogue = json.loads((HERE.parent/'r166/plan.json').read_bytes())
    action_source = next(row for row in catalogue['actions'] if row['id'] == action)
    if receipt['source_sha256'] != action_source['candidate_sha256']:
        raise ValueError('Wrong source for action render')
    layer = 'lower' if axis == 'coat' else 'upper'
    is_base = appearance == catalogue['coats' if axis=='coat' else 'shields'][0]
    sparse = layer=='lower' and action.startswith('moving_aim_')
    samples = action_source['samples']
    phases = range(0, samples, 2 if sparse else 1)
    color, ids = layer+'_beauty', layer+'_id'
    required = [color] + ([ids] if axis=='shield' or is_base else [])
    rows = {key(row):row for row in receipt['rows']}
    expected = {(phase, facing, name) for phase in phases for facing in range(8) for name in required}
    if len(rows)!=len(receipt['rows']) or set(rows)!=expected:
        raise ValueError('Wrong passes or incomplete native sprites')
    reference = BASE/'_work/raw'/action
    source_data = (reference/'frames.json').read_bytes()
    raw = json.loads(source_data)
    original = {(row['phase_index'], row['horse_facing']):row for row in raw['frames']}
    base_atlas = BASE/'_work/atlas'/action/layer
    atlas = json.loads((base_atlas/'manifest.json').read_bytes())
    if hash_file(base_atlas/'frames.tsv') != atlas['frames_tsv_sha256']:
        raise ValueError('Changed base atlas table')
    if raw['input_sha256'] != receipt['source_sha256']:
        raise ValueError('Render and existing atlas use different scenes')
    size = tuple(raw['camera']['canvas'])
    py = raw['camera']['pivot_px_top_left'][1]
    green = np.clip(np.rint(config['mask']['green_intercept']+config['mask']['green_slope_per_px']*(np.arange(size[1])[:,None]-py)),0,255).astype('uint8')
    output.mkdir(parents=True, exist_ok=False)
    metrics = dict(saved_rgb_values_changed=0, maximum_base_rgb_delta=0,
                   base_id_red_maximum=0, verified_crops=0)
    pages = []
    if sparse:
        if len(atlas['pages']) != 1:
            raise ValueError('Expected one original horse page for compact packing')
        table = source_boxes(base_atlas, atlas)
        active = [phase * 8 + facing for phase in phases for facing in range(8)]
        locations, compact_size = compact_layout(table, active)
    else:
        locations = None

    def rendered(phase, facing, name):
        record = rows[phase,facing,name]
        return read_rgba(pixels, record['png'], record['sha256'], size)

    with ExitStack() as resources:
        shadow = None
        if layer=='lower':
            shadow = SharedShadow(resources.enter_context(ZipFile(shadow_path)), source_data, config['shadow'])
        for page_index, page in enumerate(atlas['pages']):
            previous_dims = tuple(page['size'])
            dims = compact_size if sparse else previous_dims
            base_color = read_rgba(base_atlas,page['file'],page['sha256'],previous_dims)
            base_mask = read_rgba(base_atlas,page['mask'],page['mask_sha256'],previous_dims)
            canvas = Image.new('RGBA', dims)
            mask = Image.new('RGBA', dims)
            packed = []
            for frame in (f for f in atlas['frames'] if f['page']==page_index):
                phase, facing = divmod(frame['slot'], 8)
                if phase not in phases:
                    continue
                image = rendered(phase, facing, color)
                team = rendered(phase, facing, ids) if ids in required else None
                if is_base:
                    before = original[phase,facing]['images'][layer]
                    historical = read_rgba(reference,before['path'],before['sha256'],size)
                    delta = np.abs(np.asarray(historical,dtype=np.int16)-np.asarray(image,dtype=np.int16))
                    metrics['maximum_base_rgb_delta'] = max(metrics['maximum_base_rgb_delta'], int(delta[:,:,:3].max()))
                    if np.any(delta[:,:,3]):
                        raise ValueError(f'Base alpha changed at {phase}/{facing}')
                    before = original[phase,facing]['images'][ids]
                    historical = read_rgba(reference,before['path'],before['sha256'],size)
                    delta = np.abs(np.asarray(historical,dtype=np.int16)-np.asarray(team,dtype=np.int16))
                    metrics['base_id_red_maximum'] = max(metrics['base_id_red_maximum'],int(delta[:,:,0].max()))
                x, y, w, h = (frame[field] for field in ('x','y','w','h'))
                previous = (x,y,x+w,y+h)
                if sparse:
                    x, y = locations[frame['slot']]
                dest = (x,y,x+w,y+h)
                box = tuple(frame['box'])
                historical_crop = base_color.crop(previous)
                historical_mask = base_mask.crop(previous)
                if shadow:
                    name = f'{phase:03d}_{facing}'
                    image = shadow.composite(name,image,historical_crop_to_alpha(historical_crop, box, size),
                                             historical_crop_to_alpha(historical_mask, box, size))
                crop = image.crop(box)
                if image.getbbox()!=box or crop.getchannel('A').tobytes()!=historical_crop.getchannel('A').tobytes():
                    raise ValueError(f'Variant bounds or alpha changed at {phase}/{facing}')
                if layer=='upper' and team is not None:
                    a = np.asarray(image.getchannel('A'))
                    field = np.zeros((size[1],size[0],4), dtype=np.uint8)
                    field[:,:,0] = np.asarray(team.getchannel('R'))
                    field[:,:,1], field[:,:,3] = green, a
                    field[a==0] = 0
                    mask_crop = Image.fromarray(field).crop(box)
                else:
                    mask_crop = historical_mask
                metrics['saved_rgb_values_changed'] += int(np.count_nonzero(np.asarray(crop)[:,:,:3]!=np.asarray(historical_crop)[:,:,:3]))
                canvas.paste(crop,(x,y))
                mask.paste(mask_crop,(x,y))
                packed.append((dest,sha256(crop.tobytes()).digest(),sha256(mask_crop.tobytes()).digest()))
            paths = [output/page['file'], output/page['mask']]
            for image, path in zip((canvas,mask),paths):
                image.save(path,compress_level=4)
            with Image.open(paths[0]) as read_color, Image.open(paths[1]) as read_mask:
                for box, expected_color, expected_mask in packed:
                    if (sha256(read_color.crop(box).tobytes()).digest()!=expected_color or
                            sha256(read_mask.crop(box).tobytes()).digest()!=expected_mask):
                        raise ValueError('Packed atlas pixels changed during readback')
            metrics['verified_crops'] += len(packed)
            pages.append(dict(file=paths[0].name,mask=paths[1].name,size=dims,
                              sha256=hash_file(paths[0]),mask_sha256=hash_file(paths[1])))
    if metrics['verified_crops']!=len(phases)*8 or (not is_base and metrics['saved_rgb_values_changed']==0):
        raise ValueError('Incomplete or unchanged appearance')
    if sparse:
        with (output/'frames.tsv').open('x',encoding='utf8',newline='') as stream:
            writer = csv.writer(stream, delimiter='\t', lineterminator='\n')
            writer.writerow(HEADER)
            for slot in range(samples*8):
                phase, facing = divmod(slot,8)
                source = (phase & ~1)*8+facing
                row = table[source]
                x,y = locations[source]
                writer.writerow([slot,row[1],0,x,compact_size[1]-y-int(row[6]),*row[5:]])
    else:
        (output/'frames.tsv').write_bytes((base_atlas/'frames.tsv').read_bytes())
    result = dict(schema='border-rider-timed-layer-check/1', action=action, axis=axis, key=appearance,
                  renderer_wall_seconds=job['elapsed_seconds'], passes=receipt['passes'],
                  scene_setup_seconds=receipt['setup_seconds'], verify_pack_seconds=perf_counter()-started,
                  render_receipt_sha256=hash_file(pixels/'PROBE.json'),
                  job_receipt_sha256=hash_file(run/'RUN.json'), pages=pages, metrics=metrics,
                  frames_tsv_sha256=hash_file(output/'frames.tsv'), dense_slots=samples*8,
                  installed=False)
    (output/'TIMING.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf8')
    return result


def historical_crop_to_alpha(crop, box, size):
    alpha = Image.new('L',size)
    alpha.paste(crop.getchannel('A'),box[:2])
    return alpha.tobytes()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('run', type=Path)
    parser.add_argument('--shadow', type=Path)
    args = parser.parse_args()
    run = args.run.resolve(strict=True)
    if run.parent != (HERE.parent/'r172/_work').resolve():
        parser.error('Expected an owned native run')
    output = HERE/'_work'/run.name
    print(json.dumps(verify_and_pack(run,output,args.shadow),indent=2))


if __name__=='__main__':
    main()
