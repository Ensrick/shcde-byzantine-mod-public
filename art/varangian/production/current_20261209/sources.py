"""Resolve exact reviewed scenes before the native export loads any of them."""
import hashlib
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
VAR = ROOT/'art/varangian'
REVIEW = VAR/'review'
TOOLS = VAR/'review_tools'
WORK = ROOT/'_work/varangian/production_20261209'
APPEARANCE = TOOLS/'round_shield_helmet_r2/REVIEW_RECEIPT.json'
STATES = ('walk','idle','melee0','melee1','celebrate','deathA','deathC','deathB','climb')


def read(path):
    return json.loads(path.read_text(encoding='utf-8-sig'))


def sha(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream,'sha256').hexdigest()


def write(path,value):
    with path.open('x',encoding='utf-8') as stream:
        json.dump(value,stream,indent=2)
        stream.write('\n')


def approval(folder,date,scene=None):
    evidence = TOOLS/folder/f'AUTHOR_APPROVAL_{date}.json'
    record = read(evidence)
    assert '3D-APPROVED' in record['state'], evidence
    return (ROOT/(scene or record['candidate']), record['candidate_sha256'], evidence)


def reviewed(folder, expected, evidence='manifest.json'):
    path = REVIEW/folder/evidence
    record = read(path)
    scene = Path(record['candidate'])
    if not scene.is_absolute():
        scene = path.parent/scene if len(scene.parts)==1 else ROOT/scene
    assert record['candidate_sha256'].startswith(expected), path
    return scene,record['candidate_sha256'],path


def private_records():
    """Approved clips that need a runtime route outside the carrier's slots."""
    yield 'danish_axe', 'sprint', *reviewed('danish_sprint_carry_r8', '37bfc92b', 'build_checks.json')
    for state, filename, field in (
        ('shield_adjust', 'sword_weighted_sword_idle_r5/AUTHOR_SHIELD_APPROVAL_2026-10-10.json', 'candidate'),
        ('sword_adjust', 'sword_rear_cloak_review_r1/AUTHOR_SWORD_APPROVAL_2026-10-11.json', 'native_scene'),
    ):
        evidence = TOOLS/filename
        record = read(evidence)
        yield 'sword_shield', state, ROOT/record[field], record['candidate_sha256'], evidence


def records():
    danish_fall = approval('danish_melee_early_ragdoll_r4','2026-12-09')
    axe_fall = approval('axe_weighted_death_r1','2026-10-14')
    groups = {
        'danish_axe': (
            reviewed('danish_walk_upright_r3','3aa4a532'),
            reviewed('danish_alert_idle_r1','d804d1a9'),
            reviewed('danish_overhead_extension_r9','eb8ed8de'),
            reviewed('danish_horizontal_arm_drive_r21','9186157b'),
            reviewed('danish_cheer_r1','0f5d2d9f'),
            danish_fall,danish_fall,
            reviewed('danish_arrow_death_r2','65680f6e','build_checks.json'),
            approval('danish_held_climb_r3','2026-12-09'),
        ),
        'sword_shield': (
            approval('sword_walk_carry_loop_r1','2026-10-10',
                     'art/varangian/review/sword_walk_carry_loop_r1/candidate.blend'),
            approval('sword_combat_stagger_r6','2026-10-13'),
            reviewed('sword_backswing_r4','707b84f5'),
            reviewed('sword_body_drive_r7','f51f0acc'),
            reviewed('sword_celebrate_r2','b6607a30'),
            reviewed('sword_disease_r5','611922f1'),
            approval('sword_melee_cloak_join_r1','2026-10-09'),
            approval('sword_arrow_clearance_r3','2026-10-09'),
            approval('sword_climb_cloak_fit_r1','2026-10-09'),
        ),
        'one_hand_axe': (
            approval('axe_walk_roll_reverse_r3','2026-12-08'),
            approval('axe_combat_idle_r1','2026-10-13'),
            approval('axe_sword_overhead_r2','2026-10-14'),
            approval('axe_sword_horizontal_r1','2026-10-14'),
            approval('axe_sword_celebrate_r1','2026-10-14'),
            axe_fall,axe_fall,
            approval('axe_arrow_death_r1','2026-10-15'),
            approval('axe_ladder_climb_r2_refresh_20261025','2026-10-25'),
        ),
    }
    for loadout,scenes in groups.items():
        for state,(path,digest,evidence) in zip(STATES,scenes,strict=True):
            yield loadout,state,path,digest,evidence


def freeze(records_to_check):
    actual = {}
    actions = []
    for loadout,state,path,digest,evidence in records_to_check:
        if path not in actual:
            actual[path] = sha(path)
        assert actual[path]==digest,(loadout,state,digest,actual[path],path)
        actions.append(dict(loadout=loadout,state=state,scene=path.relative_to(ROOT).as_posix(),
                            scene_sha256=digest,evidence=evidence.relative_to(ROOT).as_posix(),
                            evidence_sha256=sha(evidence)))
    return actions, len(actual)


if __name__=='__main__':
    import argparse

    parser = argparse.ArgumentParser()
    parser.add_argument('--private-only', action='store_true')
    args = parser.parse_args()
    WORK.mkdir(parents=True,exist_ok=True)
    if args.private_only:
        actions, count = freeze(private_records())
        write(WORK/'private-inputs.json', dict(actions=actions, native_route='pending'))
        print('Verified', count, 'additional approved scenes for private runtime routing')
        raise SystemExit(0)
    actions, count = freeze(records())
    appearance = read(APPEARANCE)['verify']
    library = Path(appearance['candidate_library'])
    assert sha(library)==appearance['candidate_sha256']
    write(WORK/'inputs.json',dict(actions=actions,appearance=dict(library=library.relative_to(ROOT).as_posix(),
        library_sha256=sha(library),displayed_receipt=APPEARANCE.relative_to(ROOT).as_posix(),
        displayed_receipt_sha256=sha(APPEARANCE),patterns=appearance['packed_paint_materials'])))
    print('Verified',len(actions),'action slots across',count,'unique approved scenes')
