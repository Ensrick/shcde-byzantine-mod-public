"""Offline narrow rollback tests. No game paths, processes or install lock touched."""
import importlib.util
from pathlib import Path
import tempfile

spec = importlib.util.spec_from_file_location('startup_promotion', Path(__file__).parents[1] / 'promote.py')
promotion = importlib.util.module_from_spec(spec)
spec.loader.exec_module(promotion)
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


with tempfile.TemporaryDirectory(prefix='startup-art-rollback-') as scratch:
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
    guard = Guard()
    protected = guard.inventory(game, set(promotion.BASELINES))
    abi_calls = []

    def abi(label):
        abi_calls.append(label)
        return 'PASS: controlled offline ABI boundary'

    # Missing generic receipt must not prevent exact two-file recovery.
    result = promotion.restore_providers(game, rows, backups, protected, guard, abi)
    check(set(result['restored']) == set(promotion.BASELINES), 'Restore both known candidates')
    check(abi_calls == ['root-abi-restored'], 'Check ABI after restoration')
    check(guard.closed_calls >= 3 and guard.installer_calls >= 3, 'Recheck game and installer before writes')
    for row in rows:
        check(promotion.sha(game / row['target']) == row['replaces'], 'Exact baseline restored')
        check(promotion.sha(backups[row['target']].with_name('failed-' + row['source'])) == row['sha256'],
              'Failed candidate retained')
    check(guard.inventory(game, set(promotion.BASELINES)) == protected, 'Protected file preserved')
    result = promotion.restore_providers(game, rows, backups, protected, guard, abi)
    check(result['restored'] == [], 'Already-baseline recovery is idempotent')

    # A failed pair copy can leave one candidate and one unchanged baseline.
    (game / rows[0]['target']).write_bytes(b'candidate-0')
    result = promotion.restore_providers(game, rows, backups, protected, guard, abi)
    check(result['restored'] == [rows[0]['target']], 'Recover a partially installed pair')
    check(all(promotion.sha(game / r['target']) == r['replaces'] for r in rows),
          'Both baselines verified after partial-pair recovery')

    # A foreign second target must refuse before restoring even the first target.
    (game / rows[0]['target']).write_bytes(b'candidate-0')
    (game / rows[1]['target']).write_bytes(b'foreign owner update')
    prior = {r['target']: promotion.sha(game / r['target']) for r in rows}
    try:
        promotion.restore_providers(game, rows, backups, protected, guard, abi)
        raise AssertionError('Foreign target was accepted')
    except RuntimeError as error:
        check('Unexpected current provider' in str(error), 'Foreign target refusal')
    check(prior == {r['target']: promotion.sha(game / r['target']) for r in rows}, 'No write on foreign target')

    # A damaged independent backup is not used, even with a known candidate.
    (game / rows[1]['target']).write_bytes(b'candidate-1')
    backups[rows[1]['target']].write_bytes(b'bad backup')
    prior = {r['target']: promotion.sha(game / r['target']) for r in rows}
    try:
        promotion.restore_providers(game, rows, backups, protected, guard, abi)
        raise AssertionError('Damaged backup was accepted')
    except RuntimeError as error:
        check('Independent rollback backup differs' in str(error), 'Bad backup refusal')
    check(prior == {r['target']: promotion.sha(game / r['target']) for r in rows}, 'No write on bad backup')

print('PASS:', checks, 'offline two-provider recovery checks; actual game and ABI untouched')
