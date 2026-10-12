"""Offline narrow rollback tests. No game paths, processes or install lock touched."""
import importlib.util
from pathlib import Path
import tempfile
from unittest.mock import patch

spec = importlib.util.spec_from_file_location('startup_promotion', Path(__file__).parents[1] / 'promote.py')
promotion = importlib.util.module_from_spec(spec)
spec.loader.exec_module(promotion)
release_spec = importlib.util.spec_from_file_location('startup_release', Path(__file__).parents[1] / 'release.py')
release = importlib.util.module_from_spec(release_spec)
release_spec.loader.exec_module(release)
checks = 0


def check(value, message):
    global checks
    if not value:
        raise AssertionError(message)
    checks += 1


class Guard:
    closed_calls = 0
    installer_calls = 0

    def game_closed(self):
        self.closed_calls += 1

    def no_other_installer(self):
        self.installer_calls += 1

    def inventory(self, game, skipped):
        return {p.relative_to(game).as_posix(): promotion.sha(p)
                for p in (game / 'BepInEx/plugins').rglob('*')
                if p.is_file() and p.relative_to(game).as_posix() not in skipped}


with tempfile.TemporaryDirectory(prefix='startup-hash-rollback-') as scratch:
    base = Path(scratch)
    game = base / 'game'
    backups = {}
    rows = []
    original_baselines = promotion.BASELINES.copy()
    for index, target in enumerate(original_baselines):
        before = ('baseline-' + str(index)).encode()
        after = ('candidate-' + str(index)).encode()
        installed = game / target
        installed.parent.mkdir(parents=True)
        installed.write_bytes(after)
        backup = base / ('before-' + installed.name)
        backup.write_bytes(before)
        backups[target] = backup
        baseline_hash = promotion.sha(backup)
        promotion.BASELINES[target] = (baseline_hash, original_baselines[target][1])
        rows.append({'target': target, 'source': installed.name, 'sha256': promotion.sha(installed),
                     'replaces': baseline_hash, 'version': original_baselines[target][1]})
    protected_path = game / 'BepInEx/plugins/foreign/settings.json'
    protected_path.parent.mkdir()
    protected_path.write_text('{"unchanged":true}', encoding='utf-8')
    stage = base / 'stage'
    stack = {}
    for row in rows:
        captured = stage / 'stack' / row['target']
        captured.parent.mkdir(parents=True, exist_ok=True)
        captured.write_bytes(backups[row['target']].read_bytes())
        stack[row['target']] = row['replaces']
    native_inputs = ('Managed/mscorlib.dll', 'MonoBleedingEdge/EmbedRuntime/mono.dll',
                     'Data/Plugins/x86_64/CrusaderDE.dll', 'BepInEx/core/core.dll',
                     'BepInEx/patchers/patcher.dll')
    for target in native_inputs:
        live = game / target
        captured = stage / 'stack' / target
        live.parent.mkdir(parents=True, exist_ok=True)
        captured.parent.mkdir(parents=True, exist_ok=True)
        live.write_bytes(('protected-' + target).encode())
        captured.write_bytes(live.read_bytes())
        stack[target] = promotion.sha(live)
    baseline_hashes = {r['target']: r['replaces'] for r in rows}

    def verify_restored_stack():
        promotion.check_stack(game, stage, stack, baseline_hashes)
    guard = Guard()
    protected = guard.inventory(game, set(promotion.BASELINES))
    abi_calls = []

    def abi(label):
        abi_calls.append(label)
        return 'PASS: controlled offline ABI boundary'

    # Missing generic receipt must not prevent exact two-file recovery.
    result = promotion.restore_providers(game, rows, backups, protected, guard, abi, verify_restored_stack)
    check(set(result['restored']) == set(promotion.BASELINES), 'Restore both known candidates')
    check(abi_calls == ['root-abi-restored'], 'Check ABI after restoration')
    check(guard.closed_calls >= 3 and guard.installer_calls >= 3, 'Recheck game and installer before writes')
    for row in rows:
        check(promotion.sha(game / row['target']) == row['replaces'], 'Exact baseline restored')
        check(promotion.sha(backups[row['target']].with_name('failed-' + row['source'])) == row['sha256'],
              'Failed candidate retained')
    check(guard.inventory(game, set(promotion.BASELINES)) == protected, 'Protected file preserved')
    result = promotion.restore_providers(game, rows, backups, protected, guard, abi, verify_restored_stack)
    check(result['restored'] == [], 'Already-baseline recovery is idempotent')

    # A failed pair copy can leave one candidate and one unchanged baseline.
    (game / rows[0]['target']).write_bytes(b'candidate-0')
    result = promotion.restore_providers(game, rows, backups, protected, guard, abi, verify_restored_stack)
    check(result['restored'] == [rows[0]['target']], 'Recover a partially installed pair')
    check(all(promotion.sha(game / r['target']) == r['replaces'] for r in rows),
          'Both baselines verified after partial-pair recovery')

    # A foreign second target must refuse before restoring even the first target.
    (game / rows[0]['target']).write_bytes(b'candidate-0')
    (game / rows[1]['target']).write_bytes(b'foreign owner update')
    prior = {r['target']: promotion.sha(game / r['target']) for r in rows}
    try:
        promotion.restore_providers(game, rows, backups, protected, guard, abi, verify_restored_stack)
        raise AssertionError('Foreign target was accepted')
    except RuntimeError as error:
        check('Unexpected current provider' in str(error), 'Foreign target refusal')
    check(prior == {r['target']: promotion.sha(game / r['target']) for r in rows}, 'No write on foreign target')

    # A damaged independent backup is not used, even with a known candidate.
    (game / rows[1]['target']).write_bytes(b'candidate-1')
    backups[rows[1]['target']].write_bytes(b'bad backup')
    prior = {r['target']: promotion.sha(game / r['target']) for r in rows}
    try:
        promotion.restore_providers(game, rows, backups, protected, guard, abi, verify_restored_stack)
        raise AssertionError('Damaged backup was accepted')
    except RuntimeError as error:
        check('Independent rollback backup differs' in str(error), 'Bad backup refusal')
    check(prior == {r['target']: promotion.sha(game / r['target']) for r in rows}, 'No write on bad backup')

    # Every target's rollback output hazards are checked before even the first
    # provider or retained copy changes. Existing exact retained copies are safe.
    backups[rows[1]['target']].write_bytes(b'baseline-1')
    temp = (game / rows[1]['target']).with_name(rows[1]['source'] + '.owner-rollback')
    retained = backups[rows[1]['target']].with_name('failed-' + rows[1]['source'])

    def refused_recovery(fragment):
        before = {r['target']: promotion.sha(game / r['target']) for r in rows}
        try:
            promotion.restore_providers(game, rows, backups, protected, guard, abi, verify_restored_stack)
            raise AssertionError('Unsafe recovery accepted')
        except RuntimeError as error:
            check(fragment in str(error), 'Specific recovery hazard refused')
        check(before == {r['target']: promotion.sha(game / r['target']) for r in rows},
              'Complete preflight refuses before first provider write')

    temp.mkdir()
    refused_recovery('Unexpected rollback temporary')
    temp.rmdir()
    # Model lexists reporting a dangling link; unlike exists this must reject.
    real_lexists = promotion.os.path.lexists
    with patch.object(promotion.os.path, 'lexists',
                      side_effect=lambda path: Path(path) == temp or real_lexists(path)):
        refused_recovery('Unexpected rollback temporary')
    retained.write_bytes(b'foreign retained output')
    refused_recovery('Unexpected retained-candidate')
    check(retained.read_bytes() == b'foreign retained output', 'Foreign retained output not overwritten')
    retained.unlink()
    retained.mkdir()
    refused_recovery('Unexpected retained-candidate')
    retained.rmdir()

    # Recovery restores the owned pair but refuses to declare success if a
    # protected native/core/Mono file changed; it never restores foreign bytes.
    drifted = game / native_inputs[0]
    original = drifted.read_bytes()
    drifted.write_bytes(b'foreign runtime update')
    try:
        promotion.restore_providers(game, rows, backups, protected, guard, abi, verify_restored_stack)
        raise AssertionError('Native/core drift accepted after recovery')
    except RuntimeError as error:
        check('Reviewed executable stack changed' in str(error), 'Recovery rebinds full protected stack')
    check(all(promotion.sha(game / r['target']) == r['replaces'] for r in rows),
          'Known providers recovered before reporting foreign stack drift')
    check(drifted.read_bytes() == b'foreign runtime update', 'Foreign runtime update preserved')
    drifted.write_bytes(original)
    verify_restored_stack()
    for target in native_inputs:
        live = game / target
        saved = live.read_bytes()
        live.write_bytes(b'changed protected executable')
        try:
            verify_restored_stack()
            raise AssertionError('Protected executable drift accepted')
        except RuntimeError as error:
            check(target in str(error), 'Managed/native/core/patcher/Mono hash rebound')
        live.write_bytes(saved)
    captured = stage / 'stack' / native_inputs[0]
    captured.write_bytes(b'changed captured executable')
    try:
        verify_restored_stack()
        raise AssertionError('Frozen stack drift accepted')
    except RuntimeError as error:
        check('Reviewed executable stack changed' in str(error), 'Frozen stack rebound too')
    captured.write_bytes(original)

    # Resolve output paths before any deployment writes, including containment
    # through a not-yet-created child directory and the game root itself.
    for unsafe in (game, game / 'new-stage' / 'nested'):
        try:
            promotion.outside_game(game, unsafe)
            raise AssertionError('Stage inside live game accepted')
        except RuntimeError as error:
            check('outside the live game' in str(error), 'Game-contained stage rejected')
    check(not (game / 'new-stage').exists(), 'Containment checks make no stage writes')
    promotion.outside_game(game, stage)
    check(True, 'Separate stage accepted')

    # Approval binds the plan and committed sources as well as candidate bytes.
    commit, plan_sha = 'a' * 40, 'b' * 64
    review = ('Result: **PASS**\nSource commit: `' + commit + '`\nPlan SHA-256: `' + plan_sha + '`\n' +
              '\n'.join(name + ' SHA-256: `' + row['sha256'] + '`'
                        for name, row in zip(('Preview', 'Units'), rows)))
    promotion.check_review(review, commit, plan_sha, rows)
    check(True, 'Exact labeled approval accepted')
    for altered in (review.replace(plan_sha, 'c' * 64), review.replace(commit, 'd' * 40),
                    review.replace('Source commit:', 'Other commit:'),
                    review.replace('Result: **PASS**', 'Result: **PASSING**'),
                    review + '\nPlan SHA-256: `' + plan_sha + '`'):
        try:
            promotion.check_review(altered, commit, plan_sha, rows)
            raise AssertionError('Non-exact approval accepted')
        except RuntimeError as error:
            check('Independent review must bind exact' in str(error), 'Altered or missing review marker refused')

    # Inventory is independently derived from the commit, including the release
    # child and rollback child. Omitting a binding cannot omit its verification.
    check(promotion.EXTRA == release.EXTRA and promotion.MANDATORY == release.MANDATORY,
          'Build and independent promotion input inventories agree')
    files = [promotion.REL + '/' + name for name in promotion.MANDATORY]
    files += [promotion.REL + '/additional-input.cs', promotion.REL + '/obj/generated.cs']
    frozen = base / 'frozen'
    repo = base / 'repo'
    for path in promotion.EXTRA:
        for root in (repo, frozen):
            output = root / path
            output.parent.mkdir(parents=True, exist_ok=True)
            output.write_text('committed tool\n', encoding='utf-8')
    with patch.object(promotion.subprocess, 'check_output', return_value='\n'.join(files)):
        expected = promotion.required_source_paths(repo, commit)
        check(promotion.REL + '/additional-input.cs' in expected and
              promotion.REL + '/obj/generated.cs' not in expected, 'All consumed scoped texts required')
        binding = {'fixed': True}
        plan = {'sourceCommit': commit, 'sourceBindings': {p: binding for p in expected}}
        with patch.object(promotion, 'source_binding', return_value=binding):
            promotion.check_source_bindings(repo, plan, frozen)
            check(True, 'Complete committed source bindings accepted')
            for removed in (promotion.REL + '/release.py', 'tools/abi/rollback_abi_migration.py'):
                incomplete = dict(plan, sourceBindings={p: b for p, b in plan['sourceBindings'].items() if p != removed})
                try:
                    promotion.check_source_bindings(repo, incomplete, frozen)
                    raise AssertionError('Missing consumed source binding accepted')
                except RuntimeError as error:
                    check('input inventory differs' in str(error), 'Missing release/rollback binding refused')
            (repo / promotion.EXTRA[0]).write_bytes(b'foreign shared tool change')
            try:
                promotion.check_source_bindings(repo, plan, frozen)
                raise AssertionError('Current shared tool drift accepted')
            except RuntimeError as error:
                check('Current shared tool differs' in str(error), 'Live executed tool bound before import')
    with patch.object(release.subprocess, 'check_output', return_value=b'unrelated orchestrator'):
        try:
            release.bind_running_release(repo, commit)
            raise AssertionError('Stale release implementation accepted')
        except RuntimeError as error:
            check('Running release.py differs' in str(error), 'Running orchestrator binds committed implementation')
    check({'automatic_post_digest_reset_failure', 'explicit_partial_input_reset_failure'} <=
          set(release.CRYPTO_CONTRACTS), 'Both reset failure contracts mandatory in crypto gate')

print('PASS:', checks, 'offline two-provider recovery checks; actual game and ABI untouched')
