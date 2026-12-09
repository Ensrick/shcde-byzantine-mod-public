"""Record the reviewed thrust handoff and its remaining contact defects."""
import hashlib
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
WORK = REPO / '_work/hospitaller-thrust-join-r40'
OLD = REPO / '_work/hospitaller-thrust-cloth-r39/bake_a'


def read(path):
    return json.loads(path.read_text(encoding='utf-8'))


def write(path, value):
    path.write_text(json.dumps(value, indent=2) + '\n', encoding='utf-8')


def sha(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def counts(readback):
    return {'sampled_phases': readback['frames'], 'affected_phases': readback['affected_phases'],
            'layer_pairs': sum(row['layers'] for row in readback['contacts']),
            'self_pairs': {role: sum(row[role]['self_pairs'] for row in readback['contacts'])
                           for role in ('mantle', 'cloak')}}


def main():
    folder = WORK / 'scene_corrected'
    scene = folder / 'inspection_frozen.blend'
    bake = read(folder / 'bake.json')
    native = read(folder / 'display_readback.json')
    media = read(WORK / 'media.json')
    assert sha(scene) == bake['candidate_sha256'] == native['candidate_sha256'] == media['candidate_sha256']
    assert sha(Path(media['gif'])) == media['gif_sha256']
    original_review = WORK / 'approved_motion_reference_r39.gif'
    assert sha(original_review) == '2928a0516a320ef2650919ddb7ee9023aa8e7169ffafaa9e693fc3688e6a627c'
    assert native['exact_native_samples'] and len(media['frames']) == 25
    assert bake['join']['body_endpoint_error'] == 0.
    for role in bake['join']['garments'].values():
        for key in ('corrected_join', 'first_step', 'last_step'):
            assert role[key]['maximum'] == 0.
    receipt = dict(date='2026-12-09', issue='X-ORDERS-03',
        status='PROPOSED matched thrust cloth handoff and restored texture preview',
        author_response='This looks good', author_scope='R39 general motion, with explicit settling and gray cloth corrections.',
        original_gif=dict(path=str(original_review), sha256=sha(original_review)),
        scene=str(scene), scene_sha256=sha(scene), blender='5.2.0 LTS fbe6228777e7',
        join=bake['join'], media=media, readback=dict(
            sample_errors=native['maximum_sample_errors'],
            linear_interpolation_passed=native['linear_interpolation_passed'],
            original_surface_counts=counts(read(OLD / 'display_readback.json')),
            joined_surface_counts=counts(native)),
        open=['Cloth contact fit and half-frame interpolation precision',
              'Shared ready-idle and other attack connectors', 'Full export and game review'])
    write(HERE / 'join_checkpoint.json', receipt)
    text = ('R40 thrust cloth handoff diagnostic 2026-12-09. Author likes R39 motion and requests smooth settle '
            'and correct cloth appearance. Restored named Tabard cloth UV and Mantle emblem UV on triangulated garments. '
            'Eased existing cloth samples into the same drape on the 121..193 action clock, with zero endpoint '
            'position and step differences. Main strike samples and body kept. Matched game/side ON/OFF preview. '
            'Surface crossings remain and increased on the tested blend, so cloth fit remains open. '
            'Other action joins, original half-frame precision concern, export and game OPEN. '
            'art/hospitaller/thrust_cloth_r39/join_checkpoint.json.')
    board = REPO / 'PROJECT_WORK_ITEMS.json'
    item = next(i for parent in read(board)['deliverables'] for i in parent['items'] if i['id']=='X-ORDERS-03')
    assert item['status'] == 'open' and text not in item['evidence']
    old = '          "evidence": ' + json.dumps(item['evidence'], ensure_ascii=False) + ','
    new = '          "evidence": ' + json.dumps(item['evidence']+' '+text, ensure_ascii=False) + ','
    checklist = 'art/hospitaller/ON_FOOT_SWORD_SHIELD_CHECKLIST.md'
    prior = ('R39 paired cloth diagnostic 2026-12-09: baked playback, shoulder clipping and cape catch open; '
             'thrust_cloth_r39/review_checkpoint.json.')
    updated = ('R40 paired cloth diagnostic 2026-12-09: matched thrust endpoints and restored named UVs; '
               'contact fit and other action joins open; thrust_cloth_r39/join_checkpoint.json.')
    anchor = ' | Approve equipment/ready pose and complete one-handed sword/shield motions with baked garments, then verify all required native action coverage. |'
    names = ('bake.py', 'join.py', 'probe_material.py', 'record_join.py', 'join_checkpoint.json', 'README.md')
    spec = dict(whole=[(HERE/name).relative_to(REPO).as_posix() for name in names], rows=[
        dict(path='PROJECT_WORK_ITEMS.json', text='', replace=[[old, new]]),
        dict(path='ISSUES.md', text='', replace=[[anchor, ' '+text+anchor]]),
        dict(path=checklist, text='', replace=[[prior, updated]]),
        dict(path='WORK_LOG.md', text='2026-12-09 Sol X-ORDERS-03 '+text)])
    write(HERE/'commit_join_spec.json', spec)
    (HERE/'commit_join_message.txt').write_text('art: restore thrust garment UVs and match ready endpoints\n',encoding='utf-8')


if __name__ == '__main__':
    main()
