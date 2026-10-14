"""Seal the personally inspected complete scan previews without editing frozen media."""
from datetime import datetime, timezone
from pathlib import Path
from adapter import ROOT, OWN, c

order = ('front_quarter', 'rear_quarter', 'right_side')
inputs = {}
components = {}
source_keys = []
for view in order:
    bank, spec, freeze = c.verify_bank('slow_scan_' + view + '_v1')
    receipt_path = bank / 'review/MEDIA.json'
    media = c.read(receipt_path)
    clip = media['views'][view]
    c.require(clip['decoded_frames'] == 173 and clip['unique_native_pngs'] == 144
              and clip['source_and_decoded_pixel_checks'] and len(clip['sheets']) == 9,
              'Complete inspected phase bank required')
    c.require(c.sha(clip['video']) == clip['sha256'], 'Inspected movie changed')
    components[view] = {'media_receipt': str(receipt_path), 'sha256': c.sha(receipt_path),
                        'video': clip['video'], 'video_sha256': clip['sha256'],
                        'frame_rgb_error_mean': clip['mean_abs_rgb_error'],
                        'frame_rgb_error_max': clip['maximum_frame_mean_abs_error'],
                        'sheets_personally_viewed': clip['sheets'],
                        'native_key_indices_personally_viewed': [0, 38, 98, 143]}
    render = c.read(bank / 'RENDER.json')
    phases = c.unique_phases(spec)
    for index in [0, 38, 98, 143]:
        row = render['views'][view][str(phases[index])]
        c.require(c.sha(row['path']) == row['sha256'], 'Inspected original PNG changed')
        source_keys.append({'view': view, 'index': index, 'path': row['path'], 'sha256': row['sha256']})
    for path in [bank/'SPEC.json', bank/'FREEZE.json', bank/'INTENT.json', bank/'RENDER.json',
                 bank.parent/(bank.name+'_dispatch')/'COMPLETED.json']:
        inputs[str(path)] = c.sha(path)
    for path in (bank/'review').rglob('*'):
        if path.is_file():
            inputs[str(path)] = c.sha(path)
    if 'recovery_authority' in media:
        for key in ('proof', 'failed_wrapper'):
            path = media['recovery_authority'][key]
            c.require(c.sha(path) == media['recovery_authority'][key+'_sha256'], 'Recovery evidence changed')
            inputs[path] = c.sha(path)

overview_path = ROOT/'overview_v1/OVERVIEW.json'
overview = c.read(overview_path)
c.require(overview['frames'] == 173 and overview['fps'] == 30 and overview['panels_checked'] == 519
          and overview['order'] == list(order) and len(overview['sheets']) == 9
          and overview['export_allowed'] is False, 'Complete original-order overview required')
c.require(c.sha(overview['video']) == overview['video_sha256'], 'Overview changed')
for path in (ROOT/'overview_v1').rglob('*'):
    if path.is_file():
        inputs[str(path)] = c.sha(path)
for path in OWN.glob('*.py'):
    inputs[str(path)] = c.sha(path)
front = ROOT/'pixel_reviews/front_v1.json'
inputs[str(front)] = c.sha(front)

review = ROOT/'pixel_reviews/all_views_v1.json'
c.write_new(review, {'status':'COMPLETE THREE-VIEW PIXEL REVIEW; AUTHOR/MOTION STYLE/CAPE/CONTACT/GAME APPROVAL PENDING',
    'created_utc':datetime.now(timezone.utc).isoformat(), 'components':components,
    'overview_receipt':str(overview_path), 'overview_sha256':c.sha(overview_path),
    'overview_sheets_personally_viewed':overview['sheets'], 'original_key_pngs_personally_viewed':source_keys,
    'scope':'All27 component chronological decoded sheets and all9 overview chronological sheets personally inspected. Twelve original key PNGs viewed at native480x576. Every173 decoded frame per view and519 overview panels checked by bound original native PNG transport gates.',
    'observations':['One gradual first glance, hold, slower opposite glance, hold and recovery replace the previous repeated rapid yaw. No fast repeated head alternation visible in any completed view.',
                    'The first glance includes a slight downward head tilt; author style/readability decision remains open.',
                    'Paired grip remains close to the chest, body/armor/sleeves/skirt/purple cloth/boots appear continuous and stable throughout reviewed sequences. No new disappearance or grip reversal observed.',
                    'Overview order frontquarter/rearquarter/rightside and complete declared endpoint hold are consistent. Captions sit outside original full-size body panels.',
                    'Cape absent. EEVEE32 highlights and floor differ from Cycles; shading acceptance not inferred.',
                    'G59 original wrapper remains FAILED/REFUSED with native exit UNKNOWN; original pixels revalidated and recovered for offline visual review only. No clean native-exit or export claim.'],
    'author_approval':False, 'cape_approval':False, 'complete_contact_approval':False,
    'native_game_cadence_approval':False, 'export_allowed':False, 'native_launches_by_media_agent':0,
    'original_native_or_producer_edits':0, 'seal_recipe_sha256':c.sha(Path(__file__))})
inputs[str(review)] = c.sha(review)
for path,digest in inputs.items():
    c.require(c.sha(path) == digest, 'Final delivery input changed')
freeze_path = ROOT/'DELIVERY_FREEZE.json'
c.write_new(freeze_path, {'status':'FROZEN OFFLINE VISUAL-REVIEW MEDIA; NO EXPORT/AUTHOR ACCEPTANCE',
    'files':inputs, 'pixel_review':str(review), 'pixel_review_sha256':c.sha(review),
    'movies':4, 'unique_original_pngs':432, 'output_frames_per_movie':173, 'fps':30,
    'seconds_per_movie':173/30, 'source_action_seconds':4.75, 'explicit_endpoint_hold_frames':30,
    'G59_wrapper_failed_native_exit_unknown':True, 'export_allowed':False})
print({'pixel_review':str(review),'sha256':c.sha(review),'delivery_freeze':str(freeze_path),
       'freeze_sha256':c.sha(freeze_path),'bound_files':len(inputs)})
