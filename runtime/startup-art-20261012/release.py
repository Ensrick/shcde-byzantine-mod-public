"""Build only the pinned two-assembly startup correction; never start the game.

check copies the scoped working sources to a disposable, nonpromotable stage.
build-export archives an exact commit and emits the only promotable plan.
install revalidates that plan and delegates writes to the shared installer.
The separately reviewed promote.py owns the outer transaction/rollback guard.
"""
import argparse
import datetime
import hashlib
import io
import json
import shutil
import subprocess
import sys
import tarfile
from pathlib import Path

REL = 'runtime/startup-art-20261012'
KINDS = ('Preview', 'Units')
TOOLS = ('tools/abi', 'tools/game_install', 'tools/dependencies')
EXTRA = ('tools/abi/AbiCheck/AbiCheck.csproj', 'tools/abi/AbiCheck/Program.cs',
         'tools/abi/install_abi_migration.py', 'tools/game_install/install_lock.py',
         'tools/abi/AbiMigrateVerify/AbiMigrateVerify.csproj', 'tools/abi/AbiMigrateVerify/Program.cs',
         'tools/dependencies/check_script_extender.ps1')
MANDATORY = ('DeferredArt.cs', 'UnitsLoader.cs', 'PreviewLoader.cs', 'Program.cs',
             'ProbeTool.csproj', 'Helpers.csproj', 'FixtureHost.cs', 'release.py',
             'preview-recipe.json', 'units-recipe.json', 'promote.py',
             'tests/promotion_checks.py', 'tests/CoreChecks.csproj',
             'tests/CoreChecks.cs', 'tests/CoreStubs.cs',
             'README.md', 'INCIDENT.md', 'CHANGELOG.md')
TEXT_SUFFIXES = ('.cs', '.csproj', '.py', '.md', '.json', '.ps1', '.props', '.targets')
MANAGED = 'Stronghold Crusader Definitive Edition_Data/Managed'
MANAGED_PINS = {
    MANAGED + '/Assembly-CSharp.dll': 'bc8b6a395f01d48557db413600c8dd8d1fdfd3abdf97bfbbb68a3c56b04fd789',
    MANAGED + '/UnityEngine.CoreModule.dll': 'e468e19789d608b41e2c7fe4f367c7082fece7d1883f568e75870f6c5384cc86',
    MANAGED + '/UnityEngine.ImageConversionModule.dll': '1fe9119a493265849938f734e384a7a63cf6b8c75ed20c43c742feb601eba8ed',
}
COVERAGE = ('Actual installed/candidate CLR loader, parser, FrameArt getter and explicit '
            'Preview release bodies run in nondeployable fixtures with tracked Unity and '
            'heraldry stubs. Source kernel and mutation checks cover declared contracts. '
            'The fixture does not measure real PNG decode/GPU upload, physical RAM, '
            'renderer/native callbacks, game startup timing or author acceptance. '
            'Later demand residency depends on the pages used; no eviction is added.')


def sha(path):
    digest = hashlib.sha256()
    with Path(path).open('rb') as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b''):
            digest.update(block)
    return digest.hexdigest()


def write(path, value):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, indent=2) + '\n', encoding='utf-8')


def read(path):
    return json.loads(Path(path).read_text(encoding='utf-8-sig'))


def run(command, log, expected=0, cwd=None):
    result = subprocess.run(list(map(str, command)), cwd=cwd, capture_output=True,
                            text=True, encoding='utf-8', errors='replace')
    Path(log).parent.mkdir(parents=True, exist_ok=True)
    Path(log).write_text(result.stdout + result.stderr, encoding='utf-8')
    if result.returncode != expected:
        raise RuntimeError('Command exit ' + str(result.returncode) + ', expected ' +
                           str(expected) + ': ' + str(command[0]) + '\n' +
                           result.stdout[-1800:] + result.stderr[-1800:])
    return result


def git(repo, *arguments):
    return subprocess.check_output(['git', '-C', str(repo), *map(str, arguments)],
                                   text=True, encoding='utf-8').strip()


def within(root, relative):
    candidate = (Path(root) / relative).resolve()
    if not candidate.is_relative_to(Path(root).resolve()):
        raise RuntimeError('Path escapes root: ' + str(relative))
    return candidate


def outside_game(game, path):
    if Path(path).resolve().is_relative_to(game.resolve()):
        raise RuntimeError('Output/staging must be outside the live game.')


def source_paths(repo, ref=None):
    if ref:
        files = git(repo, 'ls-tree', '-r', '--name-only', ref, '--', REL).splitlines()
    else:
        files = [p.relative_to(repo).as_posix() for p in (repo / REL).rglob('*') if p.is_file()]
    paths = sorted(p for p in files if p.endswith(TEXT_SUFFIXES) and
                   not any(part in ('bin', 'obj', '__pycache__') for part in Path(p).parts))
    missing = set(REL + '/' + p for p in MANDATORY) - set(paths)
    if missing:
        raise RuntimeError('Incomplete scoped source: ' + ', '.join(sorted(missing)))
    return tuple(paths) + EXTRA


def tools_clean(repo, inputs=()):
    dirty = git(repo, 'status', '--porcelain', '--', *TOOLS, *inputs)
    if dirty:
        raise RuntimeError('Uncommitted build/deployment inputs; do not sweep shared edits.\n' + dirty)


def binding(repo, ref, relative, exported):
    blob = subprocess.check_output(['git', '-C', str(repo), 'show', ref + ':' + relative])
    archived = Path(exported).read_bytes()
    if b'\0' in blob or b'\0' in archived or blob.replace(b'\r\n', b'\n') != archived.replace(b'\r\n', b'\n'):
        raise RuntimeError('Committed source differs from export: ' + relative)
    return {'blobSHA256': hashlib.sha256(blob).hexdigest(), 'exportSHA256': sha(exported)}


def freeze(repo, stage, ref, inputs):
    frozen = stage / 'src'
    frozen.mkdir()
    if ref:
        archive = subprocess.check_output(['git', '-C', str(repo), 'archive', '--format=tar', ref, '--', *inputs])
        with tarfile.open(fileobj=io.BytesIO(archive)) as tar:
            for member in tar.getmembers():
                within(frozen, member.name)
            tar.extractall(frozen, filter='data')
        return {p: binding(repo, ref, p, frozen / p) for p in inputs}
    for relative in inputs:
        target = within(frozen, relative)
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(repo / relative, target)
        if sha(repo / relative) != sha(target):
            raise RuntimeError('Working source changed during capture: ' + relative)
    return {p: {'workingSHA256': sha(frozen / p)} for p in inputs}


def capture_stack(game, baseline, stage):
    # Captured logs/configs need not remain current. The exact executable build
    # dependencies must still equal their stable captured bytes before building.
    inventory = read(baseline / 'stack-inventory.json')
    if inventory.get('stable') is not True:
        raise RuntimeError('Preserved stack capture is not stable.')
    result, refreshed = {}, {}
    stack = stage / 'stack'
    stack.mkdir()
    strict_prefixes = ('BepInEx/core/', 'BepInEx/patchers/',
                       'BepInEx/plugins/000shcdese/', 'BepInEx/plugins/ByzantineSdk/',
                       'BepInEx/plugins/ByzantineTeamHeraldry/',
                       'BepInEx/plugins/ByzantinePreview/', 'BepInEx/plugins/ByzantineUnits/',
                       'Stronghold Crusader Definitive Edition_Data/')
    original = {r['path']: r for r in inventory['files'] if r['path'].lower().endswith(('.dll', '.exe'))}
    primary = read(baseline / 'capture.json')
    if primary.get('stable') is not True:
        raise RuntimeError('Primary preserved capture is not stable.')
    primary_rows = {r['path']: r for r in primary['files']}
    for relative, fingerprint in MANAGED_PINS.items():
        if relative in primary_rows:
            row = primary_rows[relative]
            if row.get('stable') is not True or row['sha256'] != fingerprint or sha(within(baseline, relative)) != fingerprint:
                raise RuntimeError('Primary managed dependency differs from pin: ' + relative)
        # The two Unity modules were reviewed/read in the captured game but not
        # copied into the initial plugin-only stack. Pin them explicitly here.
        original[relative] = {'path': relative, 'sha256': fingerprint, 'stable': True,
                              'explicitManagedPin': True}
    # Other chats may legitimately finish an unrelated support plugin while this
    # correction is developed. Refresh those executable bytes stably; they are
    # never write targets. Preserve all directly used build/native inputs exactly.
    live_plugins = {p.relative_to(game).as_posix() for p in (game / 'BepInEx/plugins').rglob('*')
                    if p.is_file() and p.suffix.lower() in ('.dll', '.exe')}
    for relative in sorted(live_plugins - set(original)):
        if relative.startswith(strict_prefixes):
            raise RuntimeError('Unexpected new executable in a pinned dependency: ' + relative)
        original[relative] = {'path': relative, 'sha256': None, 'stable': True}
    for row in original.values():
        relative = row['path']
        before = within(baseline / 'stack', relative)
        live = within(game, relative)
        if row.get('stable') is not True or (row['sha256'] is not None and
                                           not row.get('explicitManagedPin') and sha(before) != row['sha256']):
            raise RuntimeError('Captured executable dependency corrupt/unstable: ' + relative)
        fingerprint = sha(live)
        if relative.startswith(strict_prefixes) and fingerprint != row['sha256']:
            raise RuntimeError('Pinned captured/live executable dependency drift: ' + relative)
        saved = within(stack, relative)
        saved.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(live, saved)
        if sha(saved) != fingerprint or sha(live) != fingerprint:
            raise RuntimeError('Executable changed during stable capture: ' + relative)
        result[relative] = fingerprint
        if fingerprint != row['sha256']:
            refreshed[relative] = {'capturedSHA256': row['sha256'], 'buildSHA256': fingerprint,
                                   'sourceCopyMatchesLiveBeforeAndAfter': True, 'writeTarget': False}
    if not result:
        raise RuntimeError('Empty captured executable stack.')
    write(stage / 'build-stack.json', result)
    write(stage / 'foreign-stack-refresh.json', refreshed)
    return result


def verify_stack(game, stage, expected):
    for relative, fingerprint in expected.items():
        if sha(within(stage / 'stack', relative)) != fingerprint or sha(within(game, relative)) != fingerprint:
            raise RuntimeError('Build/live executable dependency changed: ' + relative)
    current_plugins = {p.relative_to(game).as_posix() for p in (game / 'BepInEx/plugins').rglob('*')
                       if p.is_file() and p.suffix.lower() in ('.dll', '.exe')}
    if current_plugins != {p for p in expected if p.startswith('BepInEx/plugins/')}:
        raise RuntimeError('Live plugin executable inventory changed; rebuild against the current stack.')


def currency(frozen, game, output):
    run(['pwsh', '-NoProfile', '-File', frozen / EXTRA[-1], '-GamePath', game,
         '-OutputPath', output], output.with_suffix('.log'))
    result = read(output)
    if result.get('current') is not True or result.get('passed') is not True:
        raise RuntimeError('Fresh official Script Extender currency gate failed.')
    return result


def abi(frozen, game, log, bundle=None, plugin=None):
    dll = frozen / 'tools/abi/AbiCheck/bin/Release/net9.0/AbiCheck.dll'
    command = ['dotnet', dll, '--game', game, '--native']
    if bundle:
        command += ['--env', bundle]
    if plugin:
        command += ['--plugin', plugin]
    result = run(command, log)
    line = next((p.strip() for p in result.stdout.splitlines() if p.startswith('PASS:')), None)
    if not line:
        raise RuntimeError('No ABI PASS line for ' + ('candidate' if plugin else 'whole install'))
    return line


def build_project(project, log, properties=()):
    return run(['dotnet', 'build', project, '-c', 'Release', '-nologo', '-v', 'q', *properties], log)


def fixture(tool, stack, before, candidate, helper, recipe, output, log, baseline):
    run(['dotnet', tool, 'fixture', stack, before, candidate, helper, recipe, output],
        log, expected=1 if baseline else 0)
    report = read(output / 'report.json')
    # RED must be the eager-allocation defect, not a thrown setup/load failure.
    if report.get('failure') is not None or report.get('behaviorPassed') is not True:
        raise RuntimeError('Production CLR fixture setup/behavior failed: ' + str(report.get('failure')))
    if baseline:
        if report.get('passed') is not False or report.get('demandLoaded') is not False:
            raise RuntimeError('Actual installed baseline did not reproduce eager allocation.')
    elif report.get('passed') is not True or report.get('demandLoaded') is not True:
        raise RuntimeError('Candidate production CLR regression did not pass.')
    if report['inputSha256'].lower() != sha(candidate):
        raise RuntimeError('Fixture report is for different production bytes.')
    return report


def build(a, repo, game):
    committed = a.mode == 'build-export'
    ref = git(repo, 'rev-parse', a.source_ref + '^{commit}') if committed else None
    inputs = source_paths(repo, ref)
    tools_clean(repo, inputs if committed else ())
    stage = Path(a.out).resolve()
    outside_game(game, stage)
    stage.mkdir(parents=True, exist_ok=False)
    bindings = freeze(repo, stage, ref, inputs)
    frozen = stage / 'src'
    source = frozen / REL
    baseline = Path(a.baseline).resolve()
    stack_hashes = capture_stack(game, baseline, stage)
    stack = stage / 'stack'
    current = currency(frozen, game, stage / 'currency-build.json')
    if stack_hashes.get(current['installedRelativePath']) != current['installedSha256'].lower():
        raise RuntimeError('Fresh currency check names a different frozen SE.')
    build_project(source / 'ProbeTool.csproj', stage / 'probe-build.log')
    build_project(frozen / EXTRA[0], stage / 'abi-build.log')
    tool = source / 'bin/Release/net9.0/StartupArtProbeTool.dll'
    bundle = stage / 'bundle'
    bundle.mkdir()
    files, scopes, recipes, helpers, tests = [], {}, {}, {}, {}
    run([sys.executable, source / 'tests/promotion_checks.py'], stage / 'promotion-tests.log')
    tests['promotion'] = (stage / 'promotion-tests.log').read_text(encoding='utf-8').splitlines()
    for kind in KINDS:
        lower = kind.lower()
        recipe_path = source / (lower + '-recipe.json')
        recipe = read(recipe_path)
        recipes[kind] = recipe
        before = within(stack, recipe['Target'])
        if sha(before) != recipe['BeforeSHA256']:
            raise RuntimeError('Actual ' + kind + ' baseline differs from recipe.')
        reference = stage / (lower + '-compile-only.dll')
        run(['dotnet', tool, 'ref', stack, before, reference, kind], stage / (lower + '-ref.log'))
        helper_work = stage / 'helper-work'
        properties = ['-p:Kind=' + kind, '-p:KindReference=Byzantine' + kind,
                      '-p:CompileReference=' + str(reference), '-p:ManagedPath=' + str(stack / MANAGED),
                      '-p:StackPath=' + str(stack), '-p:HelperWork=' + str(helper_work),
                      '-p:PathMap=' + str(frozen) + '=/_/committed-startup-art']
        build_project(source / 'Helpers.csproj', stage / (lower + '-helper-build.log'), properties)
        helper = helper_work / ('bin/' + kind + '/ByzantineStartupArt.' + kind + '.Helpers.dll')
        helpers[kind] = {'path': helper.relative_to(stage).as_posix(), 'sha256': sha(helper)}
        candidate = bundle / Path(recipe['Target']).name
        command = ['dotnet', tool, 'patch', stack, before, candidate, helper, recipe_path, stage / (lower + '-scope.json')]
        run(command, stage / (lower + '-patch.log'))
        duplicate = stage / ('determinism/' + candidate.name)
        repeated = list(command)
        repeated[5] = duplicate
        repeated[-1] = stage / (lower + '-determinism-scope.json')
        run(repeated, stage / (lower + '-determinism.log'))
        if sha(duplicate) != sha(candidate):
            raise RuntimeError('Same frozen inputs produced different candidate bytes: ' + kind)
        command[2] = 'test'
        command[-1] = stage / (lower + '-test-scope.json')
        run(command, stage / (lower + '-scope-tests.log'))
        tests[lower + '-scope'] = (stage / (lower + '-scope-tests.log')).read_text(encoding='utf-8').splitlines()
        tests[lower + '-determinism'] = {'sameFrozenInputsSameCandidateBytes': True, 'sha256': sha(candidate)}
        scopes[kind] = read(stage / (lower + '-scope.json'))
        if scopes[kind].get('result') != 'PASS' or scopes[kind]['helperSHA256'] != sha(helper):
            raise RuntimeError('Transformation source/helper scope failed.')
        for name, dll, is_baseline in (('baseline', before, True), ('candidate', candidate, False)):
            if is_baseline:
                # ProbeTool refuses its input/output module arguments aliasing,
                # even in fixture mode. Preserve an equal-byte isolated input.
                dll = stage / (lower + '-baseline-fixture-input.dll')
                shutil.copy2(before, dll)
                if sha(dll) != sha(before):
                    raise RuntimeError('Baseline fixture input copy differs.')
            tests[lower + '-' + name] = fixture(tool, stack, before, dll, helper, recipe_path,
                                                stage / (lower + '-' + name + '-fixture'),
                                                stage / (lower + '-' + name + '-fixture.log'), is_baseline)
        # The same committed core is compiled against both actual FrameArt aliases.
        core_work = stage / ('core-' + lower)
        build_project(source / 'tests/CoreChecks.csproj', stage / (lower + '-core-build.log'),
                      ['-p:UnitLoader=' + ('true' if kind == 'Units' else 'false'),
                       '-p:BaseIntermediateOutputPath=' + str(core_work / 'obj') + '/',
                       '-p:OutputPath=' + str(core_work / 'bin') + '/',
                       '-p:AppendTargetFrameworkToOutputPath=false'])
        run(['dotnet', core_work / 'bin/CoreChecks.dll'], stage / (lower + '-core-tests.log'))
        tests[lower + '-core'] = (stage / (lower + '-core-tests.log')).read_text(encoding='utf-8').splitlines()
        files.append({'source': candidate.name, 'target': recipe['Target'], 'sha256': sha(candidate),
                      'replaces': recipe['BeforeSHA256'], 'version': recipe['AfterVersion'], 'sourceCommit': ref})
    before_abi = abi(frozen, game, stage / 'abi-before.log')
    candidate_abi = abi(frozen, game, stage / 'abi-candidate-resolution.log', bundle)
    explicit_abi = {kind: abi(frozen, game, stage / (kind.lower() + '-abi-explicit.log'),
                               bundle, bundle / Path(recipes[kind]['Target']).name) for kind in KINDS}
    verify_stack(game, stage, stack_hashes)
    if committed:
        for relative in inputs:
            if binding(repo, ref, relative, frozen / relative) != bindings[relative]:
                raise RuntimeError('Frozen source binding drift at build completion.')
        write(bundle / 'new-files.json', files)
    plan = {'schema': 'byzantine_startup_art_plan/1', 'promotable': committed,
            'createdAtUTC': datetime.datetime.now(datetime.timezone.utc).isoformat(),
            'sourceCommit': ref, 'sourceBindings': bindings, 'recipes': recipes,
            'files': files, 'scopes': scopes, 'helpers': helpers, 'buildStack': stack_hashes,
            'foreignStackRefresh': read(stage / 'foreign-stack-refresh.json'),
            'dependencyCurrency': current, 'beforeABI': before_abi, 'candidateABI': candidate_abi,
            'explicitCandidateABI': explicit_abi, 'tests': tests, 'coverage': COVERAGE,
            'liveAcceptance': 'PENDING', 'gameStartedOrControlled': False}
    write(stage / 'plan.json', plan)
    print(('BUILD-EXPORT PASS' if committed else 'CHECK PASS (NONPROMOTABLE)') +
          ': two exact-production candidates, baseline RED/candidate GREEN, source/core/scope '
          'checks, fresh SE, whole-resolution/native and explicit-candidate ABI. Author timing remains pending.')


def install(a, repo, game):
    stage = Path(a.plan).resolve().parent
    outside_game(game, stage)
    plan = read(a.plan)
    if plan.get('schema') != 'byzantine_startup_art_plan/1' or plan.get('promotable') is not True or not plan.get('sourceCommit'):
        raise RuntimeError('Only committed build-export plans may be installed.')
    inputs = source_paths(repo, plan['sourceCommit'])
    tools_clean(repo, inputs)
    frozen = stage / 'src'
    source = frozen / REL
    if set(plan['sourceBindings']) != set(inputs):
        raise RuntimeError('Frozen source input inventory changed.')
    for relative in inputs:
        if binding(repo, plan['sourceCommit'], relative, frozen / relative) != plan['sourceBindings'][relative]:
            raise RuntimeError('Frozen committed source binding drift: ' + relative)
    # The shared installer infers its Git repository from its own location and
    # incrementally builds that repository's committed tools. Bind these exact
    # current sources to the export before invoking it at that original path.
    for relative in EXTRA:
        if (repo / relative).read_bytes().replace(b'\r\n', b'\n') != (frozen / relative).read_bytes().replace(b'\r\n', b'\n'):
            raise RuntimeError('Current shared tool differs from reviewed export: ' + relative)
    if read(stage / 'bundle/new-files.json') != plan['files'] or len(plan['files']) != 2:
        raise RuntimeError('Two-file install manifest changed.')
    expected_targets = set()
    tool = source / 'bin/Release/net9.0/StartupArtProbeTool.dll'
    build_project(source / 'ProbeTool.csproj', stage / 'promote-probe-build.log')
    build_project(frozen / EXTRA[0], stage / 'promote-abi-build.log')
    for kind in KINDS:
        recipe_path = source / (kind.lower() + '-recipe.json')
        recipe = read(recipe_path)
        if recipe != plan['recipes'][kind]:
            raise RuntimeError('Recipe changed: ' + kind)
        expected_targets.add(recipe['Target'])
        row = next((r for r in plan['files'] if r['target'] == recipe['Target']), None)
        if not row or row['replaces'] != recipe['BeforeSHA256'] or row['version'] != recipe['AfterVersion'] or row['sourceCommit'] != plan['sourceCommit']:
            raise RuntimeError('Manifest recipe/source identity differs.')
        candidate = within(stage / 'bundle', row['source'])
        helper = within(stage, plan['helpers'][kind]['path'])
        if sha(candidate) != row['sha256'] or sha(helper) != plan['helpers'][kind]['sha256'] or sha(game / row['target']) != row['replaces']:
            raise RuntimeError('Candidate/helper/installed baseline drift: ' + kind)
        run(['dotnet', tool, 'verify', stage / 'stack', stage / 'stack' / row['target'],
             candidate, helper, recipe_path, stage / (kind.lower() + '-fresh-scope.json')],
            stage / (kind.lower() + '-fresh-verify.log'))
        if read(stage / (kind.lower() + '-fresh-scope.json')) != plan['scopes'][kind]:
            raise RuntimeError('Fresh transformation scope differs from reviewed plan.')
    if {r['target'] for r in plan['files']} != expected_targets:
        raise RuntimeError('Unexpected write scope.')
    verify_stack(game, stage, plan['buildStack'])
    current = currency(frozen, game, stage / 'currency-promote.json')
    if current['installedSha256'].lower() != plan['dependencyCurrency']['installedSha256'].lower():
        raise RuntimeError('SE changed; rebuild and review.')
    abi(frozen, game, stage / 'abi-promote-before.log')
    abi(frozen, game, stage / 'abi-promote-resolution.log', stage / 'bundle')
    for kind in KINDS:
        abi(frozen, game, stage / (kind.lower() + '-abi-promote-explicit.log'), stage / 'bundle',
            stage / 'bundle' / Path(plan['recipes'][kind]['Target']).name)
    # The outer guard and shared installer both check game closed/one writer.
    command = [sys.executable, repo / 'tools/abi/install_abi_migration.py', '--game', game,
               '--bundle', stage / 'bundle', '--receipt-dir', stage / 'install-receipts']
    if a.dry_run:
        command.append('--dry-run')
    result = run(command, stage / ('install-dry.log' if a.dry_run else 'install.log'), cwd=repo)
    print('\n'.join(result.stdout.splitlines()[-4:]))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('mode', choices=('check', 'build-export', 'install'))
    parser.add_argument('--repo', default=str(Path(__file__).resolve().parents[2]))
    parser.add_argument('--game', required=True)
    parser.add_argument('--source-ref')
    parser.add_argument('--baseline', help='Preserved capture containing stack/ and stack-inventory.json')
    parser.add_argument('--out', help='Fresh isolated stage outside the live game')
    parser.add_argument('--plan')
    parser.add_argument('--dry-run', action='store_true')
    args = parser.parse_args()
    if args.mode in ('check', 'build-export') and not all((args.baseline, args.out)):
        parser.error('build modes require --baseline and --out')
    if args.mode == 'build-export' and not args.source_ref:
        parser.error('build-export requires --source-ref')
    if args.mode == 'check' and args.source_ref:
        parser.error('check uses working sources and is never promotable')
    if args.mode == 'install' and not args.plan:
        parser.error('install requires --plan')
    repo = Path(args.repo).resolve()
    if git(repo, 'rev-parse', '--show-toplevel').replace('\\', '/') != repo.as_posix():
        raise RuntimeError('--repo must be the repository root.')
    game = Path(args.game).resolve()
    (install if args.mode == 'install' else build)(args, repo, game)


if __name__ == '__main__':
    main()
