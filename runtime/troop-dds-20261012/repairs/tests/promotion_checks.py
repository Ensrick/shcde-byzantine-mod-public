"""Bounded temporary-file tests; real game, services, processes and ABI untouched."""
import contextlib
import importlib.util
import io
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
from types import SimpleNamespace
from unittest.mock import patch

sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location('dds_promotion', Path(__file__).parents[1] / 'promote.py')
p = importlib.util.module_from_spec(spec)
spec.loader.exec_module(p)
checks = 0


def check(value, message):
    global checks
    if not value:
        raise AssertionError(message)
    checks += 1


def refused(call, fragment):
    try:
        call()
    except RuntimeError as error:
        check(fragment in str(error), 'Specific refusal: ' + fragment)
    else:
        raise AssertionError('Expected refusal: ' + fragment)


def write(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, indent=2) + '\n', encoding='utf-8')


class Fixture:
    """Only the transaction's external process/ABI/lock boundaries are simulated."""
    def __init__(self, base):
        self.base = base
        base.mkdir(parents=True)
        self.game, self.stage, self.repo = (base / n for n in ('game', 'stage', 'repo'))
        self.stage.mkdir()
        self.repo.mkdir()
        self.closed = self.installers = 0
        self.calls, self.journal = [], []
        self.targets, self.rows = {}, []
        for index, (target, versions) in enumerate(p.TARGETS.items()):
            path = self.game / target
            path.parent.mkdir(parents=True)
            path.write_bytes(('baseline-' + str(index)).encode())
            self.targets[target] = (p.sha(path), versions[1], versions[2])
            if index < 2:
                candidate = self.stage / 'bundle' / path.name
                candidate.parent.mkdir(exist_ok=True)
                candidate.write_bytes(('candidate-' + str(index)).encode())
                self.rows.append({'target': target, 'source': path.name, 'sha256': p.sha(candidate),
                    'replaces': p.sha(path), 'version': versions[2], 'sourceCommit': 'a' * 40})
        self.native = 'Stronghold Crusader Definitive Edition_Data/Plugins/x86_64/CrusaderDE.dll'
        for name in (p.SE, self.native, 'BepInEx/core/BepInEx.dll', 'MonoBleedingEdge/EmbedRuntime/mono.dll'):
            path = self.game / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(('protected-' + name).encode())
        self.config = self.game / 'BepInEx/config/foreign.cfg'
        self.config.parent.mkdir()
        self.config.write_bytes(b'foreign configuration')
        self.stack = {}
        for path in self.game.rglob('*'):
            if path.is_file() and path.suffix in p.EXECUTABLE:
                name = path.relative_to(self.game).as_posix()
                captured = self.stage / 'stack' / name
                captured.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(path, captured)
                self.stack[name] = p.sha(path)
        self.frozen = self.stage / 'src'
        exported = self.frozen / p.REL / 'repairs/promote.py'
        exported.parent.mkdir(parents=True)
        shutil.copyfile(p.__file__, exported)
        evidence = self.stage / 'build-proof.json'
        write(evidence, {'fixtureOnly': True})
        self.plan = {'schema': 'troop_dds_dll_repair_plan/1', 'promotable': True,
            'sourceCommit': 'a' * 40, 'frozenSourceRoot': 'src', 'buildSourceHashes': {'fixture.cs': '0' * 64},
            'sourceBindings': {}, 'buildEvidence': [{'path': evidence.name, 'sha256': p.sha(evidence)}],
            'stackRoot': 'stack', 'buildStack': self.stack, 'files': self.rows,
            'baselineVersions': {r['target']: self.targets[r['target']][1] for r in self.rows}}
        write(self.stage / 'bundle/new-files.json', self.rows)
        self.save_plan()

    def save_plan(self):
        self.planfile, self.review = self.stage / 'plan.json', self.stage / 'review.md'
        write(self.planfile, self.plan)
        self.review.write_text('Result: **PASS**\nSource commit: `' + 'a' * 40 + '`\nPlan SHA-256: `' +
            p.sha(self.planfile) + '`\n' + '\n'.join(Path(r['target']).stem + ' SHA-256: `' + r['sha256'] +
            '`' for r in self.rows) + '\n', encoding='utf-8')

    def game_closed(self):
        self.closed += 1

    def no_other_installer(self):
        self.installers += 1

    def inventory(self, game, skip):
        return {path.relative_to(game).as_posix(): p.sha(path)
            for name in ('BepInEx/plugins', 'BepInEx/config') for path in (game / name).rglob('*')
            if path.is_file() and path.relative_to(game).as_posix() not in skip}

    def baseline(self):
        return {target: value[0] for target, value in self.targets.items()}

    def run(self, command, **kwargs):
        command = [str(x) for x in command]
        self.calls.append(command)
        check(kwargs['env']['BYZANTINE_INSTALL_LOCK_TOKEN'] == 'fixture-token', 'Nested child uses outer token')
        check(kwargs['env']['DOTNET_CLI_WORKLOAD_UPDATE_NOTIFY_DISABLE'] == 'true',
              'Owned child disables background SDK workload notification')
        check(kwargs['stderr'] == subprocess.STDOUT and kwargs['timeout'] == 600
              and 'capture_output' not in kwargs and hasattr(kwargs['stdout'], 'write'),
              'Owned child uses a direct evidence file and bounded wait, without PIPE capture')
        out, code = 'PASS: controlled offline boundary\n', 0
        if '-OutputPath' in command:
            write(Path(command[command.index('-OutputPath') + 1]), {'state': 'CURRENT', 'passed': True,
                'installedSha256': self.stack[p.SE].upper()})
        elif '--json' in command:
            report = Path(command[command.index('--json') + 1])
            write(report, {'NativeSha256': self.stack[self.native].upper()})
            if report.name == 'root-abi-after.json' and self.fault == 'final-abi':
                out, code = 'BROKEN: injected final ABI failure\n', 2
        elif 'install_abi_migration.py' in ' '.join(command) and '--dry-run' not in command:
            archive = self.game / 'BepInEx/plugins_archive/fixture'
            for row in self.rows:
                target = self.game / row['target']
                saved = archive / row['target']
                saved.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(target, saved)
                shutil.copyfile(self.stage / 'bundle' / row['source'], target)
            if self.fault == 'foreign-target':
                (self.game / self.rows[1]['target']).write_bytes(b'foreign owner update')
                code = 7
            elif self.fault == 'child-failure':
                code = 7
            else:
                receipt = {'schema': 'byzantine_abi_migration_install/1', 'game': str(self.game),
                    'items': [], 'newFiles': [dict(row, inputSha256=row['replaces']) for row in self.rows],
                    'backup': archive.relative_to(self.game).as_posix(), 'seSha256': self.stack[p.SE],
                    'gameStarted': False, 'otherFilesPreserved': len(self.inventory(self.game,
                        {r['target'] for r in self.rows})), 'abicheckAfterExit': 0}
                write(Path(command[command.index('--receipt-dir') + 1]) / 'fixture.json', receipt)
        elif 'install_abi_migration.py' in ' '.join(command) and self.fault == 'review-drift':
            self.review.write_text('foreign updated review', encoding='utf-8')
        elif 'install_abi_migration.py' in ' '.join(command) and self.fault == 'temp-drift':
            target = self.game / self.rows[1]['target']
            target.with_name(target.name + '.abi-new').write_bytes(b'foreign temporary appeared after dry run')
        kwargs['stdout'].write(out.encode('utf-8'))
        kwargs['stdout'].flush()
        return subprocess.CompletedProcess(command, code)

    def execute(self, fault):
        self.fault = fault
        lock = SimpleNamespace(acquire=lambda *args: 'fixture-token',
            release=lambda *args: self.journal.append(('released', args)) or True,
            journal=lambda *args: self.journal.append(('journal', args)))
        args = ['promote.py', '--repo', str(self.repo), '--game', str(self.game),
                '--plan', str(self.planfile), '--review', str(self.review)]
        # Source/export binding is tested separately below; here it is a named
        # controlled boundary so no git command or real deployment tools run.
        with patch.object(p, 'TARGETS', self.targets), patch.object(p, 'SE_SHA', self.stack[p.SE]), \
             patch.object(p, 'check_source_bindings'), patch.object(p.subprocess, 'check_output', return_value=''), \
             patch.object(p.subprocess, 'run', side_effect=self.run), patch.object(sys, 'argv', args), \
             patch.dict(sys.modules, {'install_lock': lock, 'install_abi_migration': self}), \
             contextlib.redirect_stdout(io.StringIO()):
            p.main()


with tempfile.TemporaryDirectory(prefix='dds-repair-promotion-') as scratch:
    base = Path(scratch)
    for fault in ('none', 'final-abi', 'child-failure', 'foreign-target', 'review-drift'):
        fixture = Fixture(base / fault)
        before_config = fixture.config.read_bytes()
        if fault == 'none':
            fixture.execute(fault)
            check(all(p.sha(fixture.game / r['target']) == r['sha256'] for r in fixture.rows),
                  'Success installs only reviewed subset')
            check(p.read(fixture.stage / 'root-promotion.json')['state'] == 'INSTALLED', 'Success receipt state')
            candidate = next(c for c in fixture.calls if '--json' in c and
                             'root-abi-candidates.json' in c[c.index('--json') + 1])
            check(candidate.count('--plugin') == 2 and candidate.count('--env') == 2 and '--native' in candidate,
                  'Candidates explicitly named with native and exact dependency overlay')
        elif fault == 'foreign-target':
            refused(lambda: fixture.execute(fault), 'no recovery overwrite')
            note = p.read(fixture.stage / 'root-promotion-failure.json')
            check(note['state'] == 'FAILED; recovery incomplete', 'Foreign collision remains explicit failure')
            check(p.sha(fixture.game / fixture.rows[0]['target']) == fixture.rows[0]['sha256'],
                  'Foreign second target refuses before first recovery write')
            check((fixture.game / fixture.rows[1]['target']).read_bytes() == b'foreign owner update',
                  'Foreign owned-target bytes are preserved')
        elif fault == 'review-drift':
            refused(lambda: fixture.execute(fault), 'Review or plan changed')
            check(not (fixture.stage / 'root-promotion-failure.json').exists(), 'Prewrite refusal creates no recovery claim')
            check(all(p.sha(fixture.game / r['target']) == r['replaces'] for r in fixture.rows),
                  'Changed review refuses before installer writes')
        else:
            refused(lambda: fixture.execute(fault), 'failed; see preserved stage log')
            note = p.read(fixture.stage / 'root-promotion-failure.json')
            check(note['state'] == 'FAILED; prior providers verified', 'Outer failure records verified recovery')
            check(all(p.sha(fixture.game / r['target']) == r['replaces'] for r in fixture.rows),
                  'Final ABI and missing-receipt child failures both restore exact prior DLLs')
            check(all(p.sha(fixture.stage / 'root-rollback' / ('failed-' + r['source'])) == r['sha256']
                      for r in fixture.rows), 'Failed candidates retained')
            check(any('root-abi-restored.json' in c[-1] for c in fixture.calls if '--json' in c),
                  'Whole native ABI executes after recovery')
        check(fixture.config.read_bytes() == before_config, 'Foreign configuration unchanged')
        check(fixture.journal[-1][0] == 'released', 'Lock released after success or explicit failure')
        check(fixture.closed >= 4 and fixture.installers >= 4, 'Guards rechecked throughout transaction')

    fixture = Fixture(base / 'input-refusal')
    with patch.object(p, 'TARGETS', fixture.targets), patch.object(p, 'SE_SHA', fixture.stack[p.SE]):
        p.check_bundle(fixture.stage, fixture.plan)
        check(True, 'Exact subset bundle accepted')
        original = fixture.rows[0]['version']
        fixture.rows[0]['version'] = fixture.targets[fixture.rows[0]['target']][1]
        write(fixture.stage / 'bundle/new-files.json', fixture.rows)
        refused(lambda: p.check_bundle(fixture.stage, fixture.plan), 'version or hash differs')
        fixture.rows[0]['version'] = original
        write(fixture.stage / 'bundle/new-files.json', fixture.rows)
        p.check_stack(fixture.game, fixture.stage, fixture.plan, fixture.baseline())
        check(True, 'Complete exact captured stack accepted')
        target = fixture.game / fixture.native
        original = target.read_bytes()
        target.write_bytes(b'foreign native update')
        refused(lambda: p.check_stack(fixture.game, fixture.stage, fixture.plan, fixture.baseline()),
                'Reviewed executable stack changed')
        check(target.read_bytes() == b'foreign native update', 'Foreign executable never restored by validation')
        target.write_bytes(original)
        extra = fixture.game / 'BepInEx/plugins/foreign-new.dll'
        extra.write_bytes(b'new foreign DLL')
        refused(lambda: p.check_stack(fixture.game, fixture.stage, fixture.plan, fixture.baseline()),
                'Reviewed executable inventory changed')
        extra.unlink()
        captured = fixture.stage / 'stack' / fixture.native
        captured.write_bytes(b'changed frozen capture')
        refused(lambda: p.check_stack(fixture.game, fixture.stage, fixture.plan, fixture.baseline()),
                'Reviewed executable stack changed')
        proof = fixture.stage / 'build-proof.json'
        proof.write_bytes(b'changed proof')
        refused(lambda: p.check_evidence(fixture.stage, fixture.plan), 'Candidate evidence changed')

    review = fixture.review.read_text(encoding='utf-8')
    for bad in (review.replace('**PASS**', '**PASSING**'), review.replace('a' * 40, 'b' * 40),
                review + '\nPlan SHA-256: `' + p.sha(fixture.planfile) + '`'):
        refused(lambda: p.check_review(bad, 'a' * 40, p.sha(fixture.planfile), fixture.rows),
                'Independent review must bind exact')
    for name in ('../escape', 'C:/absolute', 'a\\b', '/absolute'):
        refused(lambda: p.relative(name), 'Invalid relative path')
    refused(lambda: p.outside_game(fixture.game, fixture.game / 'new-stage'), 'outside the live game')

    name = 'actual-source.cs'
    source = fixture.frozen / name
    source.write_bytes(b'committed\r\nsource\r\n')
    with patch.object(p.subprocess, 'check_output', return_value=b'committed\nsource\n'):
        binding = p.source_binding(fixture.repo, 'a' * 40, name, fixture.frozen)
        check(binding['exportSHA256'] == p.sha(source), 'Allowed checkout EOL binds actual committed/exported bytes')
        source.write_bytes(b'foreign edited source')
        refused(lambda: p.source_binding(fixture.repo, 'a' * 40, name, fixture.frozen),
                'Committed source differs from export')
    plan = {'sourceCommit': 'a' * 40, 'buildSourceHashes': {name: 'c' * 64}, 'sourceBindings': {}}
    refused(lambda: p.check_source_bindings(fixture.repo, plan, fixture.frozen), 'source input inventory differs')
    bindings = {key: {'blobSHA256': 'c' * 64, 'exportSHA256': 'c' * 64}
                for key in set(p.MANDATORY) | set(p.EXTRA) | {name}}
    plan['sourceBindings'] = bindings
    for key in p.EXTRA:
        for root in (fixture.repo, fixture.frozen):
            destination = root / key
            destination.parent.mkdir(parents=True, exist_ok=True)
            destination.write_bytes(b'committed deployment tool\n')
    with patch.object(p, 'source_binding', return_value={'blobSHA256': 'c' * 64, 'exportSHA256': 'c' * 64}):
        p.check_source_bindings(fixture.repo, plan, fixture.frozen)
        check(True, 'Complete finite source/tool inventory plus actual build closure accepted')
        incomplete = dict(plan, sourceBindings={key: value for key, value in bindings.items()
                                              if key != p.MANDATORY[0]})
        refused(lambda: p.check_source_bindings(fixture.repo, incomplete, fixture.frozen),
                'source input inventory differs')
        (fixture.repo / p.EXTRA[0]).write_bytes(b'foreign uncommitted tool edit')
        refused(lambda: p.check_source_bindings(fixture.repo, plan, fixture.frozen),
                'Current shared tool differs')

    for hazard in ('file', 'directory', 'dangling', 'after-dry-run'):
        collision = Fixture(base / ('installer-temp-' + hazard))
        target = collision.game / collision.rows[1]['target']
        temp = target.with_name(target.name + '.abi-new')
        if hazard == 'file':
            temp.write_bytes(b'foreign installer temporary file')
        elif hazard == 'directory':
            temp.mkdir()
        if hazard == 'dangling':
            real_lexists = p.os.path.lexists
            with patch.object(p.os.path, 'lexists', side_effect=lambda path:
                              Path(path) == temp or real_lexists(path)):
                refused(lambda: collision.execute('none'), 'Existing installer temporary path')
        elif hazard == 'after-dry-run':
            refused(lambda: collision.execute('temp-drift'), 'Protected install changed')
        else:
            refused(lambda: collision.execute('none'), 'Existing installer temporary path')
        installs = [c for c in collision.calls if 'install_abi_migration.py' in ' '.join(c)]
        check(len(installs) == (1 if hazard == 'after-dry-run' else 0)
              and all('--dry-run' in c for c in installs), 'Temporary collision refuses before child real write')
        check(all(p.sha(collision.game / r['target']) == r['replaces'] for r in collision.rows),
              'All selected DLLs unchanged after second-target temporary collision')
        if hazard in ('file', 'after-dry-run'):
            check(temp.read_bytes() == (b'foreign installer temporary file' if hazard == 'file' else
                                       b'foreign temporary appeared after dry run'), 'Foreign temporary file retained byte-exact')
        elif hazard == 'directory':
            check(temp.is_dir(), 'Foreign temporary directory retained')
        check(collision.journal[-1][0] == 'released', 'Temporary refusal releases only owned lock')

    recovery = Fixture(base / 'rollback-hazards')
    owned = {r['target'] for r in recovery.rows}
    protected = recovery.inventory(recovery.game, owned)
    backups = {}
    for row in recovery.rows:
        backup = recovery.stage / ('before-' + row['source'])
        shutil.copyfile(recovery.game / row['target'], backup)
        backups[row['target']] = backup
        shutil.copyfile(recovery.stage / 'bundle' / row['source'], recovery.game / row['target'])
    with patch.object(p, 'TARGETS', recovery.targets), patch.object(p, 'SE_SHA', recovery.stack[p.SE]):
        def restore():
            return p.restore_providers(recovery.game, recovery.rows, backups, protected, recovery,
                lambda label: 'PASS: controlled ABI boundary',
                lambda: p.check_stack(recovery.game, recovery.stage, recovery.plan, recovery.baseline()))

        def refuse_before_write(fragment):
            before = {r['target']: p.sha(recovery.game / r['target']) for r in recovery.rows}
            refused(restore, fragment)
            check(before == {r['target']: p.sha(recovery.game / r['target']) for r in recovery.rows},
                  'Recovery hazard preflight makes no provider write')

        second = recovery.rows[1]
        backup = backups[second['target']]
        original = backup.read_bytes()
        backup.write_bytes(b'bad rollback source')
        refuse_before_write('Independent rollback backup differs')
        backup.write_bytes(original)
        temp = (recovery.game / second['target']).with_name(second['source'] + '.owner-rollback')
        temp.mkdir()
        refuse_before_write('Unexpected rollback temporary file')
        temp.rmdir()
        real_lexists = p.os.path.lexists
        with patch.object(p.os.path, 'lexists', side_effect=lambda path:
                          Path(path) == temp or real_lexists(path)):
            refuse_before_write('Unexpected rollback temporary file')
        retained = backup.with_name('failed-' + second['source'])
        retained.write_bytes(b'foreign retained output')
        refuse_before_write('Unexpected retained-candidate output')
        check(retained.read_bytes() == b'foreign retained output', 'Foreign retained copy preserved')
        retained.unlink()
        result = restore()
        check(set(result['restored']) == owned, 'Both exact known candidate DLLs recover')
        check(restore()['restored'] == [], 'Already restored recovery is idempotent')
        first = recovery.rows[0]
        shutil.copyfile(recovery.stage / 'bundle' / first['source'], recovery.game / first['target'])
        check(restore()['restored'] == [first['target']], 'Partial subset install recovers only changed DLL')
        shutil.copyfile(recovery.stage / 'bundle' / first['source'], recovery.game / first['target'])
        recovery.config.write_bytes(b'foreign config update')
        refused(restore, 'Protected files differ')
        check(p.sha(recovery.game / first['target']) == first['replaces'], 'Known candidate recovered despite config drift')
        check(recovery.config.read_bytes() == b'foreign config update', 'Protected drift reported without foreign overwrite')

print('PASS:', checks, 'offline DDS DLL promotion checks; real game, services, ABI and locks untouched')
