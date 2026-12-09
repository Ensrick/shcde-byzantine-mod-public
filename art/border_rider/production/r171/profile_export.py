"""Measure the old Border Rider export from its existing producer logs."""
import json
from pathlib import Path
import re
from statistics import median

HERE = Path(__file__).resolve().parent
BASE = HERE.parent / 'r164'
LEGACY = HERE.parent / 'r165' / '_work'
PHASE_LINE = re.compile(r'^## BATCHED (\S+) (lower|upper) (True|False) (\d+) (\d+) ([\d.]+)')
IMAGE_TIME = re.compile(r'^Time: (\d+):(\d+(?:\.\d+)?) \(Saving: (\d+):(\d+(?:\.\d+)?)\)')
SAMPLE_TIME = re.compile(r'\| Time:(\d+):(\d+(?:\.\d+)?) .*\| (?:Sample (\d+)/\d+|(Finished))\s*$')


def read_log(path):
    """Keep render totals from Blender distinct from the producer's wall clock."""
    arms = {}
    previous = 0.0
    count = 0
    blender_seconds = 0.0
    saving_seconds = 0.0
    sampling_seconds = 0.0
    sample_start = None
    with path.open(encoding='utf8', errors='replace') as stream:
        for line in stream:
            match = SAMPLE_TIME.search(line)
            if match:
                m, s, sample, finished = match.groups()
                now = float(m) * 60 + float(s)
                if sample == '0':
                    sample_start = now
                elif finished and sample_start is not None:
                    sampling_seconds += now - sample_start
                    sample_start = None
            match = IMAGE_TIME.match(line)
            if match:
                m, s, save_m, save_s = map(float, match.groups())
                count += 1
                blender_seconds += m * 60 + s
                saving_seconds += save_m * 60 + save_s
                continue
            match = PHASE_LINE.match(line)
            if match:
                action, layer, mask, phase, total, wall = match.groups()
                wall = float(wall)
                arm = layer + ('_id' if mask == 'True' else '_beauty')
                row = arms.setdefault(arm, dict(wall_seconds=0.0, blender_reported_seconds=0.0,
                                                png_save_seconds=0.0, sample_zero_to_finish_seconds=0.0,
                                                renders=0, last_phase=-1))
                assert int(phase) == row['last_phase'] + 1
                row['last_phase'] = int(phase)
                row['wall_seconds'] += wall - previous
                row['blender_reported_seconds'] += blender_seconds
                row['png_save_seconds'] += saving_seconds
                row['sample_zero_to_finish_seconds'] += sampling_seconds
                row['renders'] += count
                previous = wall
                count = 0
                blender_seconds = saving_seconds = sampling_seconds = 0.0
    return arms


def main():
    inputs = json.loads((BASE / 'inputs.json').read_bytes())
    pairs = sum(a['samples'] * len(a['facings']) for a in inputs['actions'])
    tally = {'base_beauty': pairs * 2, 'base_material_ids': pairs * 2,
             'base_semantic_audit': pairs, 'coat_beauty': pairs * 5,
             'shield_beauty': pairs * 6, 'shield_material_ids': pairs * 6}
    variant_jobs = len(inputs['actions']) * 11
    process_launches = len(inputs['actions']) * 4 + variant_jobs * 2
    inventory = json.loads((HERE.parent / 'r170/evidence/inventory.json').read_bytes())
    scene_bytes = sum(row['bytes'] for row in inventory['sources'])
    progress = json.loads((LEGACY / 'progress.json').read_bytes())
    watched = ['moving_aim_1', 'standing_aim_2', 'standing_aim_3']
    stages = [{k: p[k] for k in ('stage', 'elapsed_seconds', 'minimum_available_memory_bytes')}
              for p in progress['processes'] if p['stage'].split('/')[0] in watched and p.get('exit_code') == 0]
    logs = {}
    for action in watched:
        logs[action] = read_log(LEGACY / 'logs' / (action + '_raw.txt'))
        assert sum(a['renders'] for a in logs[action].values()) == 2048, logs[action]
    semantic = read_log(LEGACY / 'logs/moving_aim_1_semantic.txt')['lower_beauty']
    assert semantic['renders'] == 512
    beauty_per_image = median(sum(a['wall_seconds'] for k, a in arms.items() if k.endswith('_beauty')) / 1024
                              for arms in logs.values())
    mask_per_image = median(sum(a['wall_seconds'] for k, a in arms.items() if k.endswith('_id')) / 1024
                            for arms in logs.values())
    variant_render_hours = (pairs * 11 * beauty_per_image + pairs * 6 * mask_per_image) / 3600
    raw_receipts = [json.loads(p.read_bytes()) for p in sorted((BASE / '_work/raw').glob('*/frames.json'))]
    unique = {layer: len({frame['images'][layer]['sha256'] for record in raw_receipts for frame in record['frames']})
              for layer in ('lower', 'upper', 'lower_id', 'upper_id')}
    out = dict(actions=len(inputs['actions']), phase_facing_pairs=pairs, full_old_render_calls=tally,
               full_old_render_calls_total=sum(tally.values()), acts=logs,
               old_process_launches_full=process_launches, frozen_scene_bytes_per_launch=scene_bytes,
               old_full_stage_scene_hash_input_bytes=process_launches * scene_bytes,
               existing_raw_pairs=sum(len(r['frames']) for r in raw_receipts),
               unique_existing_png_file_hashes=unique,
               moving_aim_1_semantic=semantic, closed_processes=stages,
               measured_beauty_wall_seconds_per_image=beauty_per_image,
               measured_mask_wall_seconds_per_image=mask_per_image,
               illustrative_variant_render_hours=variant_render_hours,
               projection_limit='Extrapolation using old base per-image rates. No variant renderer timing, process startup, finish, packing, or game checks included.')
    print(json.dumps(out, indent=2))


if __name__ == '__main__':
    main()
