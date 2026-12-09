"""Record the shield-side mantle correction and exact preview evidence."""
import hashlib
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
WORK = REPO / '_work/hospitaller-thrust-shoulder-r41'


def read(path):
    return json.loads(path.read_text(encoding='utf-8'))


def write(path, data):
    path.write_text(json.dumps(data, indent=2)+'\n', encoding='utf-8')


def sha(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def main():
    folder = WORK / 'fit_d'
    scene = folder / 'inspection_frozen.blend'
    bake = read(folder/'bake.json')
    fit = read(folder/'fit.json')
    verify = read(folder/'shoulder_readback.json')
    media = read(WORK/'media.json')
    assert sha(scene) == bake['candidate_sha256'] == verify['candidate_sha256'] == media['candidate_sha256']
    assert sha(Path(media['gif'])) == media['gif_sha256']
    assert verify['corrected_emblem_peak'] == 0 and verify['baseline_emblem_peak'] > 0
    shield = 'R9 board | templar_heater'
    assert not any(row[shield] for row in verify['after'])
    assert media['views'] == ['quarter'] and media['states'] == ['clothed'] and len(media['frames']) == 25
    for sheet in media['sheets'].values():
        assert sha(Path(sheet['path'])) == sheet['sha256']
    receipt = dict(date='2026-12-09', issue='X-ORDERS-03', state='PROPOSED shield-side mantle fit',
        author_report='I see the cross now, but his upper arm clips through it. Can you fix that before moving on?',
        scene=str(scene), scene_sha256=sha(scene), source_sha256=verify['source_sha256'],
        stats=fit['stats'], half_frame_samples=verify['half_frame_samples'],
        preserved_errors=verify['preserved_errors'], saved_readback_sha256=sha(folder/'shoulder_readback.json'),
        media=media, shield_hidden_for_review=True,
        scope='Left upper-arm clearance on the sampled emblem panel; shield board checked in the equipped scene.',
        open=['Mantle contacts outside emblem panel', 'Mantle self and cloak layer intersections',
              'Author visual verdict', 'Other attacks and action joins', 'Game export and review'])
    write(HERE/'shoulder_checkpoint.json',receipt)
    text = ('R41 thrust shoulder fit 2026-12-09. Author reports upper arm through the left shoulder cross. '
            'R40 exact motion preserved. Under the tested emblem UV footprint, actual upper-arm crossing peak '
            'falls from 71 to 0 in all 145 half-frame poses. The equipped Heater1 board remains clear at those '
            'poses. Body/gear/cape match saved R40, original UV/material and 123 hard pins preserved. '
            'The shoulder-only fit retains the matched ready endpoints. Full left three-quarter GIF with shield '
            'hidden for visibility. Self and layer contacts and arm crossings outside the emblem remain. '
            'Author review, other clips, game export and acceptance OPEN. '
            'art/hospitaller/thrust_cloth_r39/shoulder_checkpoint.json.')
    board = REPO/'PROJECT_WORK_ITEMS.json'
    item = next(i for parent in read(board)['deliverables'] for i in parent['items'] if i['id']=='X-ORDERS-03')
    assert item['status']=='open' and text not in item['evidence']
    old = '          "evidence": '+json.dumps(item['evidence'],ensure_ascii=False)+','
    new = '          "evidence": '+json.dumps(item['evidence']+' '+text,ensure_ascii=False)+','
    previous = ('R40 paired cloth diagnostic 2026-12-09: matched thrust endpoints and restored named UVs; '
                'contact fit and other action joins open; thrust_cloth_r39/join_checkpoint.json.')
    latest = ('R41 left mantle fit proposed: emblem/arm contacts cleared on 145 half-frame samples; '
              'other mantle contacts and visual verdict open. thrust_cloth_r39/shoulder_checkpoint.json.')
    anchor = ' | Approve equipment/ready pose and complete one-handed sword/shield motions with baked garments, then verify all required native action coverage. |'
    files = ('shoulder_fit.py','verify_shoulder.py','record_shoulder.py','shoulder_checkpoint.json','README.md')
    write(HERE/'commit_shoulder_spec.json',dict(whole=[(HERE/name).relative_to(REPO).as_posix() for name in files],rows=[
        dict(path='PROJECT_WORK_ITEMS.json',text='',replace=[[old,new]]),
        dict(path='ISSUES.md',text='',replace=[[anchor,' '+text+anchor]]),
        dict(path='art/hospitaller/ON_FOOT_SWORD_SHIELD_CHECKLIST.md',text='',replace=[[previous,latest]]),
        dict(path='WORK_LOG.md',text='2026-12-09 Sol X-ORDERS-03 '+text)]))
    (HERE/'commit_shoulder_message.txt').write_text('art: clear the thrust mantle cross from the left upper arm\n',encoding='utf-8')


if __name__ == '__main__':
    main()
