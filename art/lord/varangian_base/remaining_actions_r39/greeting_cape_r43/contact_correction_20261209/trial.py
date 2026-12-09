"""Freeze the R43 contact trial and bind it to the original cloth recipe."""
import argparse
import hashlib
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
R43 = HERE.parent
REPO = HERE.parents[5]
PRIVATE = REPO / '.codex-tmp/lord-greeting-contact-20261209'
BASE = Path('D:/CodexArtWork/Lord_Greeting_Cape_R43/cloth_tailored_r2')
CASE = BASE.with_name('cloth_contact1_20261209')
ACTION = 'greeting_cape_r43_contact1'
NATIVE = Path('D:/CodexArtBackups/lord-varangian/greeting_cape_r43') / ACTION
CANDIDATE = NATIVE / f'Lord_R39_{ACTION}_Cape.blend'
APPROVAL = R43 / 'approved_motion_preview/AUTHOR_APPROVAL.json'
BASE_AUDIT = BASE / 'saved_audit_20261208_1/RESULTS.json'
BASE_FREEZE_SHA = '355717075d1d51616560f67a4298c6b822838e0e68c052c8dc6fd906cb977372'
BASE_AUDIT_SHA = 'e7088b198af35579512ca2e07f1fbc29da578e2a7f55efef5aa8ecf2de8ec057'
BODY_SHA = '6d442b4e4a01992939c1c065efba8d5774eff2333c9b9bd7c1037b35a2f0b1bf'
HELMET = 'Lord_Helmet_Cylinder.001'
HELMET_MARGIN = .006
SELF_DISTANCE = .003
PREPARED_FILES = ('input.npz', 'ENTRY_GATE.json', 'ACTOR_PHASES.json', 'STATIC_SIGNATURE.json', 'RESULTS.json')


def sha(path):
    with Path(path).open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def read(path):
    return json.loads(Path(path).read_text(encoding='utf-8-sig'))


def write_new(path, data):
    with Path(path).open('x', encoding='utf-8') as stream:
        json.dump(data, stream, indent=2, allow_nan=False)
        stream.write('\n')


def require(condition, description):
    if not condition:
        raise ValueError(description)


def adapter():
    sys.path.insert(0, str(R43 / 'cloth_adapter_v3'))
    import case_common
    return case_common


def contract():
    """One declared profile change with all other original validation intact."""
    common = adapter()
    definitions = common.install(CASE)
    quiet = definitions.profile_for('quiet_standing')
    require(quiet['self_distance_min'] == .002 and quiet['collider_thickness_outer'] == .003,
            'Original independent quiet profile changed')
    original_profile = definitions.profile_for
    original_dependencies = definitions.dependencies

    def profile_for(mode):
        require(mode == 'quiet_standing', 'Only the unarmed greeting is in this trial')
        return dict(original_profile(mode), self_distance_min=SELF_DISTANCE)

    def dependencies():
        files, colliders = original_dependencies()
        for path in (Path(__file__), HERE / 'native_worker.py', APPROVAL):
            files[str(path.resolve())] = sha(path)
        files[str(BASE_AUDIT.resolve())] = BASE_AUDIT_SHA
        require(HELMET in colliders, 'Exact measured helmet collider missing')
        return files, colliders

    definitions.profile_for = profile_for
    definitions.dependencies = dependencies
    return common, definitions


def replace_once(source, original, changed):
    require(source.count(original) == 1, 'Original recipe anchor changed: ' + original)
    return source.replace(original, changed)


def solve_source(source):
    """Give folded cloth clearance and use the crossed helmet face's normal."""
    source = replace_once(source, 'obj.collision.thickness_outer = .003; obj.collision.thickness_inner = .001',
                          'obj.collision.thickness_outer = HELMET_MARGIN if name == HELMET else .003; obj.collision.thickness_inner = .001')
    source = replace_once(source, 'obj.collision.cloth_friction = .025; obj.collision.use_culling = False',
                          'obj.collision.cloth_friction = .025; obj.collision.use_culling = False\n'
                          '            if name == HELMET:\n'
                          '                obj.collision.use_normal = True')
    original = "abs(settings.self_distance_min-.002)<1e-8, 'Actual R40 physics readback differs'"
    changed = "abs(settings.self_distance_min-SELF_DISTANCE)<1e-8, 'Actual trial physics readback differs'"
    source = replace_once(source, original, changed)
    original = "'actual_self_distance_min': settings.self_distance_min})"
    changed = ("'actual_self_distance_min': settings.self_distance_min, "
               "'outer_margin_per_collider': {name: bpy.data.objects['R39 collider '+name].collision.thickness_outer "
               "for name in freeze['colliders']}, 'helmet_face_normal': "
               "bpy.data.objects['R39 collider '+HELMET].collision.use_normal})")
    return replace_once(source, original, changed)


def prepare_plan():
    require(not CASE.exists() and not NATIVE.exists(), 'Preserve previous case and native output')
    require(sha(BASE / 'FREEZE.json') == BASE_FREEZE_SHA, 'Original case freeze changed')
    require(sha(BASE_AUDIT) == BASE_AUDIT_SHA, 'Original failing audit changed')
    baseline = read(BASE_AUDIT)
    require(baseline['total_body_crossings'] == 294 and baseline['total_nonadjacent_self_crossings'] == 1229,
            'Original measured failure differs')
    old = read(BASE / 'FREEZE.json')
    common, definitions = contract()
    action = dict(old['action'], action_id=ACTION)
    require(action['actor_sha256'] == BODY_SHA, 'Protected body provenance changed')
    CASE.mkdir()
    (CASE / 'TAILORED_PATTERN.npz').write_bytes(definitions.R43_PATTERN_BYTES)
    (CASE / 'ACTOR_BINDING.json').write_bytes((BASE / 'ACTOR_BINDING.json').read_bytes())
    manifest = CASE / 'ACTOR.json'
    write_new(manifest, action)
    files, colliders = definitions.dependencies()
    freeze = dict(old, action=action, case=str(CASE.resolve()), native_out=str(NATIVE.resolve()),
                  manifest_path=str(manifest.resolve()), manifest_sha256=sha(manifest),
                  pattern=str(definitions.INPUT), pattern_sha256=definitions.INPUT_SHA,
                  profile=definitions.profile_for('quiet_standing'), dependencies=files, colliders=colliders,
                  status='FROZEN R43 COLLISION TRIAL; exact approved pattern, actor and two hard clasp pins')
    require(set(key for key in old['profile'] if old['profile'][key] != freeze['profile'][key]) == {'self_distance_min'},
            'Undeclared cloth profile change')
    definitions.validate_freeze(freeze)
    parent = CASE / 'FREEZE.json'
    write_new(parent, freeze)
    plan = dict(stage='solve', scene_path=action['actor_scene'], scene_sha256=BODY_SHA,
                parent_freeze_path=str(parent.resolve()), parent_freeze_sha256=sha(parent),
                input_files={**files, str(parent.resolve()): sha(parent), str(manifest.resolve()): sha(manifest),
                             str(definitions.INPUT.resolve()): definitions.INPUT_SHA})
    for stage in ('prepare', 'solve', 'saved_audit'):
        path, source = common.stage_source(stage)
        compile(solve_source(source) if stage == 'solve' else source, str(path), 'exec')
    return plan


def audit_plan():
    common, definitions = contract()
    common.preload_core_dispatch()
    from run_saved_audit import required_files, validate_audit_freeze
    solve_path = CASE / 'dispatch_solve/SOLVE_FREEZE.json'
    solve = read(solve_path)
    build_path = NATIVE / 'RESULTS.json'
    build = read(build_path)
    receipt = read(CASE / 'TRIAL_SOLVE.json')
    require(receipt['candidate_sha256'] == build['candidate_sha256'] == sha(CANDIDATE), 'Complete trial save/readback required')
    require(build['freeze_sha256'] == sha(solve_path), 'Trial build solve authority changed')
    out = CASE / 'saved_audit'
    dispatch = CASE / 'saved_audit_dispatch'
    require(not out.exists() and not dispatch.exists(), 'Preserve existing trial audit')
    files = required_files(solve, build, solve_path)
    observer = dict(schema=1, candidate=str(CANDIDATE.resolve()), candidate_sha256=build['candidate_sha256'],
                    solve_freeze=str(solve_path.resolve()), build=str(build_path.resolve()),
                    raw=str((NATIVE / 'native_samples.npz').resolve()), files_sha256=files,
                    out=str(out.resolve()), source_sha256=BODY_SHA, native_saves=0, native_solves=0,
                    scope='Original full saved body, shell, self and replay contact audit')
    validate_audit_freeze(observer)
    dispatch.mkdir()
    path = dispatch / 'FREEZE.json'
    write_new(path, observer)
    return dict(stage='audit', scene_path=str(CANDIDATE.resolve()), scene_sha256=build['candidate_sha256'],
                audit_freeze_path=str(path.resolve()), audit_freeze_sha256=sha(path),
                input_files={**files, str(path.resolve()): sha(path)})


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--stage', choices=('solve', 'audit'), required=True)
    args = parser.parse_args()
    output = PRIVATE / 'plans' / f'{args.stage}.json'
    require(not output.exists(), 'Preserve existing plan')
    output.parent.mkdir(parents=True, exist_ok=True)
    write_new(output, prepare_plan() if args.stage == 'solve' else audit_plan())
    print(f'{args.stage} plan ready: {output}', flush=True)


if __name__ == '__main__':
    main()
