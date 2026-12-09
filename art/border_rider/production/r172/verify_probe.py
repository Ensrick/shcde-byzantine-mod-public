"""Measure exact colors, team coverage and rider/horse isolation after Blender exits."""
import argparse
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path

import numpy as np
from PIL import Image


HERE = Path(__file__).resolve().parent
REFERENCE = HERE.parent/'r164/_work/raw/moving_aim_0'


def bytes_checked(folder, name, digest):
    if Path(name).name != name:
        raise ValueError('Unexpected frame member path')
    data = (folder/name).read_bytes()
    if sha256(data).hexdigest() != digest:
        raise ValueError(f'Changed frame bytes: {name}')
    return BytesIO(data)


def rgba(folder, name, digest):
    with Image.open(bytes_checked(folder, name, digest)) as image:
        if image.size != (384, 384):
            raise ValueError('Native canvas dimensions changed')
        return np.asarray(image.convert('RGBA'))


def delta(a, b, valid=None):
    d = np.abs(a.astype(np.int16)-b.astype(np.int16))
    if valid is not None:
        d = d[valid]
    return dict(values=int(d.size), changed=int(np.count_nonzero(d)), maximum=int(d.max(initial=0)),
                mean=float(d.mean()) if d.size else None)


def verify_cpu(folder, receipt, baseline):
    rows = {(row['arm'],row['facing']):row for row in receipt['rows']}
    faces=(0,1,3,4,5,7)
    assert len(rows)==len(receipt['rows'])==12 and all(row['phase']==0 for row in rows.values())
    original={r['horse_facing']:r['images']['lower_id'] for r in baseline['frames'] if r['phase_index']==0}
    results=[]
    for face in faces:
        control=rows['baseline',face]
        modified=rows['combined_id',face]
        a=rgba(folder,control['png'],control['sha256'])
        b=rgba(folder,modified['png'],modified['sha256'])
        r=rgba(REFERENCE,original[face]['path'],original[face]['sha256'])
        visible=b[:,:,3]>32
        results.append(dict(facing=face,team_and_alpha=delta(a[:,:,[0,3]],b[:,:,[0,3]]),
                            control_cpu_vs_original_gpu=delta(a[:,:,[0,3]],r[:,:,[0,3]]),
                            lower_class=int((visible&(b[:,:,2]>128)).sum()),
                            upper_class=int((visible&(b[:,:,1]>128)).sum())))
    return dict(schema='border-rider-r172-cpu-id-comparison/1',action=receipt['action'],phase=0,facings=len(faces),
                combined_ids_exact=all(r['team_and_alpha']['changed']==0 and r['lower_class']>0 and r['upper_class']==0 for r in results),
                wall_seconds=receipt['wall_seconds'],observations=results,complete_action=False,installed=False)


def main():
    args = argparse.ArgumentParser(description=__doc__)
    args.add_argument('run', type=Path)
    args = args.parse_args()
    run = args.run.resolve(strict=True)
    if run.parent != (HERE/'_work').resolve():
        raise ValueError('Expected one owned diagnostic run')
    folder = run/'pixels'
    lifecycle = json.loads((run/'RUN.json').read_bytes())
    receipt = json.loads((folder/'PROBE.json').read_bytes())
    baseline = json.loads((REFERENCE/'frames.json').read_bytes())
    if not (lifecycle['worker_exit']==0 and lifecycle['remaining_owned_processes']==[] and lifecycle['job']['closeSucceeded']):
        raise ValueError('Native job closure was not observed')
    assert receipt['scene_sha256']==baseline['input_sha256']
    if receipt['schema']=='border-rider-r172-cpu-id-probe/1':
        report=verify_cpu(folder, receipt, baseline)
        write_report(run,report)
        return
    assert receipt['source_exporter_sha256']==baseline['exporter_sha256']
    rows = {(row['arm'], row['facing'], row['pass_name']): row for row in receipt['rows']}
    assert len(rows)==len(receipt['rows'])==80 and all(row['phase']==0 for row in rows.values())
    ref = {r['horse_facing']:r['images'] for r in baseline['frames'] if r['phase_index']==0}
    observations = []

    def image(arm, face, stage):
        row = rows[arm, face, stage]
        return rgba(folder, row['png'], row['sha256'])

    for facing in range(8):
        for layer in ['lower','upper']:
            bname, iname = layer+'_beauty', layer+'_id'
            old_beauty = ref[facing][layer]
            old_id = ref[facing][iname]
            b = image('baseline', facing, bname)
            ids = image('baseline', facing, iname)
            aov = image('aov', facing, bname)
            combo = image('combined_id', facing, iname)
            bookend = image('bookend', facing, bname)
            test_row = rows['aov', facing, bname]
            with np.load(bytes_checked(folder, test_row['fields'], test_row['fields_sha256']), allow_pickle=False) as data:
                raw, alpha = data['raw'], data['alpha']
            assert raw.shape==(384,384,3) and alpha.shape==(384,384)
            assert np.isfinite(raw).all() and np.isfinite(alpha).all()
            norm = np.divide(raw, alpha[:, :, None], out=np.zeros_like(raw), where=alpha[:, :, None]>0)
            normalized_red = np.rint(np.clip(norm[:, :, 0], 0,1)*255).astype(np.uint8)
            opaque = (aov[:,:,3]==255) & (ids[:,:,3]==255)
            visible = aov[:,:,3]>32
            combo_visible = combo[:,:,3]>32
            bad_field = 1 if layer=='lower' else 2
            good_field = 2 if layer=='lower' else 1
            observations.append(dict(facing=facing, layer=layer,
                control_beauty_vs_archive=delta(b, rgba(REFERENCE, old_beauty['path'],old_beauty['sha256'])),
                control_id_vs_archive=delta(ids, rgba(REFERENCE, old_id['path'],old_id['sha256'])),
                control_bookend=delta(b,bookend), same_render_beauty=delta(b,aov),
                combined_team_and_alpha=delta(ids[:,:,[0,3]],combo[:,:,[0,3]]),
                combined_class_other=int((combo_visible & (combo[:,:,bad_field]>128)).sum()),
                combined_class_expected=int((combo_visible & (combo[:,:,good_field]>128)).sum()),
                aov_raw_red_vs_existing_id=delta(ids[:,:,0],np.rint(np.clip(raw[:,:,0],0,1)*255).astype(np.uint8),visible),
                aov_team_opaque=delta(ids[:,:,0],normalized_red,opaque),
                aov_team_all_visible=delta(ids[:,:,0],normalized_red,visible),
                aov_class_other=int((visible & (norm[:,:,bad_field]>.5)).sum()),
                aov_class_expected=int((visible & (norm[:,:,good_field]>.5)).sum()),
                aov_class_opaque_other=int((opaque & (norm[:,:,bad_field]>.5)).sum())))

    timing = {arm: sum(row['total_seconds'] for row in rows.values() if row['arm']==arm)
              for arm in ('baseline','combined_id','aov','bookend')}
    exact = all(row['combined_team_and_alpha']['changed']==0 and row['combined_class_other']==0 and
                row['combined_class_expected']>0 for row in observations)
    beauty_exact = all(row['same_render_beauty']['changed']==0 for row in observations)
    control_exact = all(row['control_bookend']['maximum']==0 for row in observations)
    report = dict(schema='border-rider-r172-pixel-comparison/1', action=receipt['action'], phase=0, facings=8,
                  combined_ids_exact=exact, aov_beauty_exact=beauty_exact,
                  control_bookend_rgba_exact=control_exact,
                  aov_other_class_visible_pixels=sum(row['aov_class_other'] for row in observations),
                  aov_other_class_opaque_pixels=sum(row['aov_class_opaque_other'] for row in observations),
                  aov_opaque_team_maximum=max(row['aov_team_opaque']['maximum'] for row in observations),
                  aov_all_visible_team_maximum=max(row['aov_team_all_visible']['maximum'] for row in observations),
                  render_and_readback_seconds=timing, wall_seconds=receipt['arm_wall_seconds'],
                  observations=observations, complete_action=False, installed=False)
    write_report(run,report)


def write_report(run,report):
    with (run/'PIXEL_COMPARISON.json').open('x', encoding='utf8') as stream:
        json.dump(report, stream, indent=2)
        stream.write('\n')
    print(json.dumps({k:v for k,v in report.items() if k!='observations'},indent=2))


if __name__=='__main__':
    main()
