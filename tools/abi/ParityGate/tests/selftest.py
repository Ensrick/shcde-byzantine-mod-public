#!/usr/bin/env python3
"""ParityGate self-test (tools/abi/ParityGate/README.md "Self-test").

    py -3 tools/abi/ParityGate/tests/selftest.py [--work <fresh dir>] [--game <game dir>] [--skip-units] [--skip-fixtures]

Offline. Everything is built in a fresh work folder under %TEMP% (never in the repository, never in the
game): ParityGate itself and the Mono.Cecil test mutator (dotnet --artifacts-path), the fixture project and
its single-change variants, the adversarial-review regression cases (csc), and the real Units cases. All
builds use the pinned SDK (global.json in the work folder, 9.0.311, rollForward disable); the SDK actually
used is asserted and recorded. The game folder is only read. Nothing is deleted.
Exit 0 = every case behaved as expected.
"""
import argparse
import hashlib
import io
import json
import os
import pathlib
import re
import shutil
import subprocess
import sys
import tarfile
import tempfile

HERE = pathlib.Path(__file__).resolve().parent
TOOL = HERE.parent
REPO = TOOL.parents[2]
FIXTURE = HERE / 'fixtures' / 'Fixture'
VARIANTS = HERE / 'fixtures' / 'variants'
ALLOW = HERE / 'fixtures' / 'allowlists'
ADVERSARIAL = HERE / 'fixtures' / 'adversarial'
STUBS = HERE / 'fixtures' / 'stubs'
MUTATOR = HERE / 'fixtures' / 'Mutator' / 'Mutator.csproj'
SCRIPTS = REPO / 'docs' / 'issues' / 'rebaseline-20261012' / 'scripts'
REPRO66 = SCRIPTS / 'repro66.py'
PORT214 = SCRIPTS / 'port214.py'
DEFAULT_GAME = r'C:\Program Files (x86)\Steam\steamapps\common\Stronghold Crusader Definitive Edition'
REFASM = pathlib.Path(r'C:\Program Files (x86)\Reference Assemblies\Microsoft\Framework\.NETFramework\v4.8.1')
SDK = '9.0.311'  # the SDK every fold build must use (README "Fold builds")

DA5 = 'da5e9f37d73a7f6fddf15bedfc0cf4c86d665a4b9c26064d57b750b479c2c363'  # r135 base, 940052eb recipe
Q6E = '6e80b9c7b623d1861ea2c465f009c0b1b2f7f0e894c50a2330e70f1b02be2d68'  # L1 quiet recipe over da5e9f37 (never installed)
EB5 = 'eb57a0a55fd6ca439e6d5da5d1b00a1ed98fac2d1422ff390f6a1f35c90f223c'  # L1 + L2 R80 selector, Units 0.1.66
D94 = 'd94b66b9'  # L5 heraldry graft (prefix; found by SHA-256 in plugins_archive)
CE2 = 'ce2c5759'  # L6 DeferredArt (prefix)
FRAMEART = {
    'M:UnityEngine.Sprite ByzantineUnits.FrameArt::get_Sprite()': 'custom-attribute',
    'F:UnityEngine.Sprite ByzantineUnits.FrameArt::<Sprite>k__BackingField': 'field-metadata',
    'M:UnityEngine.Material[] ByzantineUnits.FrameArt::get_ChopMaterials()': 'custom-attribute',
    'F:UnityEngine.Material[] ByzantineUnits.FrameArt::<ChopMaterials>k__BackingField': 'field-metadata',
}
U178 = '178aedb3'  # installed Units
PORT_COMMIT = '756ea49e87ae5737fa5a7852a2c1115d71872706'  # PLAN.md HEAD; runtime/units, shared, fire-siphoner-flame unchanged since
REV_A = '1111111111111111111111111111111111111111'
REV_B = '2222222222222222222222222222222222222222'
REV_UNITS_B = '0123456789abcdef0123456789abcdef01234567'

# PLAN.md section 3 step 9 and TRACES.json (units chain, 6e80b9c7 and eb57a0a5): what L1 + L2 changed.
L1_METHODS = {
    'ByzantineUnits.SentinelGameplay::OnMelee',          # quiet recipe "return"
    'ByzantineUnits.SentinelGameplay::.ctor',            # quiet recipe "replace-text"
    'ByzantineUnits.VanguardPitchScoop::Drive',          # quiet recipe "remove-call" (SoundAt)
    'ByzantineUnits.EditorPanel::OnByzantineClick',      # quiet recipe "quiet-ui" (StartScrollSwish)
}
L1_TYPES = {'ByzantineAudioQuarantine.QuietPageTransition'}  # injected QuietUI helper (07e57985)
L2_METHODS = {'ByzantineUnits.SentinelMeleeAnimation::ArtSlot'}  # R80 dig/reverse-fill selector (958b21f1)
DRIVE = 'M:System.Void ByzantineUnits.VanguardPitchScoop::Drive(System.Int32,SHCDESE.Interop.GameUnit*,ByzantineUnits.VanguardPitchScoop/Scoop,System.Int32)'
HERALDRY_METHODS = {
    'M:System.Void ByzantineUnits.UnitSprites::ReleaseGhost()',
    'M:System.Void ByzantineUnits.UnitSprites::TryDrawStockCheer(UnityEngine.SpriteRenderer,ByzantineUnits.UnitSprites/Binding,System.Int32,System.Int32,System.Boolean)',
    'M:System.Void ByzantineUnits.UnitSprites::SetBodySpriteHook(UnityEngine.SpriteRenderer,System.Int32,System.Int32,System.Int32,System.Boolean,System.Int32,System.Int32)',
}
SHAPES = {
    'M:System.Void ParityFixture.Shapes::Paint(ParityFixture.SpriteRenderer,System.String)',
    'M:System.Void ParityFixture.Shapes::PaintNext(ParityFixture.SpriteRenderer)',
    'M:System.Void ParityFixture.Shapes::Dress(ParityFixture.SpriteRenderer,System.Object)',
    'M:System.Void ParityFixture.Shapes::Drive(ParityFixture.Unit*,System.Boolean)',
    'M:System.Void ParityFixture.Shapes::DriveEffect(ParityFixture.Unit*,System.Boolean)',
    'M:System.Void ParityFixture.Shapes::PaintMade(System.String)',
}
SHAPES_WRONG = {
    'M:System.Void ParityFixture.Shapes::PaintNext(ParityFixture.SpriteRenderer)',
    'M:System.Void ParityFixture.Shapes::DriveEffect(ParityFixture.Unit*,System.Boolean)',
    'M:System.Void ParityFixture.Shapes::PaintMade(System.String)',
}

LOW = getattr(subprocess, 'BELOW_NORMAL_PRIORITY_CLASS', 0)


def sha256(path):
    return hashlib.sha256(pathlib.Path(path).read_bytes()).hexdigest()


def source_digest():
    # Identity of the tool that produced the results: its source files, line endings normalized. The
    # DLL hash is also recorded, but it embeds the build path (and its spelling), so it is not portable.
    files = [TOOL / 'ParityGate.csproj', TOOL / 'Program.cs'] + sorted((TOOL / 'src').glob('*.cs'))
    h = hashlib.sha256()
    for f in files:
        h.update(f.relative_to(TOOL).as_posix().encode('utf-8') + b'\0')
        h.update(f.read_bytes().replace(b'\r\n', b'\n') + b'\0')
    return h.hexdigest()


def write_json(path, data):
    pathlib.Path(path).write_bytes((json.dumps(data, indent=2, ensure_ascii=False) + '\n').encode('utf-8'))


class SelfTest:
    def __init__(self, work, game):
        self.work = work
        self.game = pathlib.Path(game) if game else None
        self.results = []
        self.tool = None
        self.mutator = None
        self.csc = None
        self.sdk = None

    def run(self, cmd, cwd=None, env=None):
        e = dict(os.environ)
        e['DOTNET_CLI_TELEMETRY_OPTOUT'] = '1'
        if env:
            e.update(env)
        return subprocess.run([str(c) for c in cmd], cwd=str(cwd or self.work), capture_output=True, text=True, encoding='utf-8',
                              errors='replace', creationflags=LOW, env=e)

    # ---------------------------------------------------------------- toolchain
    def pin_sdk(self):
        # global.json in the work folder: every dotnet command below runs from the work folder (or below it).
        write_json(self.work / 'global.json', {'sdk': {'version': SDK, 'rollForward': 'disable'}})
        r = self.run(['dotnet', '--version'])
        self.sdk = r.stdout.strip()
        ok = r.returncode == 0 and self.sdk == SDK
        self.results.append({'case': 'sdk-pinned', 'ok': ok, 'expect': SDK, 'got': self.sdk or (r.stdout + r.stderr)})
        print(('PASS' if ok else 'FAIL') + ' sdk-pinned: ' + str(self.sdk))
        if not ok:
            raise SystemExit('the pinned SDK ' + SDK + ' is not available: ' + r.stdout + r.stderr)
        r = self.run(['dotnet', '--list-sdks'])
        m = re.search(r'^' + re.escape(SDK) + r' \[(.+)\]$', r.stdout, re.M)
        self.csc = pathlib.Path(m.group(1)) / SDK / 'Roslyn' / 'bincore' / 'csc.dll'
        if not self.csc.is_file():
            raise SystemExit('csc.dll not found at ' + str(self.csc))

    def build_project(self, csproj, name):
        out = self.work / (name + '-artifacts')
        r = self.run(['dotnet', 'build', csproj, '-c', 'Release', '-nologo', '-v', 'q', '--artifacts-path', out])
        (self.work / (name + '-build.log')).write_bytes((r.stdout + r.stderr).encode('utf-8'))
        if r.returncode != 0:
            raise SystemExit(name + ' build failed, see ' + str(self.work / (name + '-build.log')))
        stem = pathlib.Path(csproj).stem
        return out / 'bin' / stem / 'release' / (stem + '.dll')

    def build_tool(self):
        self.tool = self.build_project(TOOL / 'ParityGate.csproj', 'paritygate')
        self.mutator = self.build_project(MUTATOR, 'mutator')

    def mutate(self, src, dst, *args, refs=()):
        dst = pathlib.Path(dst)
        dst.parent.mkdir(parents=True, exist_ok=True)
        r = self.run(['dotnet', self.mutator, src, dst] + list(args), env={'MUT_REFS': ';'.join(str(x) for x in refs)})
        (dst.parent / (dst.stem + '.mutate.log')).write_bytes((r.stdout + r.stderr).encode('utf-8'))
        if r.returncode != 0:
            raise SystemExit('mutation ' + ' '.join(args) + ' failed on ' + str(src) + ': ' + r.stdout + r.stderr)
        return dst

    def build_fixture(self, name, variant=None, order='forward', revision=REV_A, pathmap='/_/', props=()):
        root = self.work / 'build' / name
        shutil.copytree(FIXTURE, root, ignore=shutil.ignore_patterns('bin', 'obj'))
        if variant:
            vdir = VARIANTS / variant
            for f in vdir.rglob('*'):
                if f.is_file():
                    target = root / f.relative_to(vdir)
                    target.parent.mkdir(parents=True, exist_ok=True)
                    shutil.copyfile(f, target)
        cmd = ['dotnet', 'build', root / 'Fixture.csproj', '-c', 'Release', '-nologo', '-v', 'q',
               '-p:FixtureOrder=' + order, '-p:SourceRevisionId=' + revision, '-p:ContinuousIntegrationBuild=true',
               '-p:PathMap=' + str(root) + '=' + pathmap] + list(props)
        r = self.run(cmd)
        (root / 'build.log').write_bytes((r.stdout + r.stderr).encode('utf-8'))
        if r.returncode != 0:
            raise SystemExit('fixture build ' + name + ' failed, see ' + str(root / 'build.log'))
        return root / 'bin' / 'Release' / 'net481' / 'ParityFixture.dll'

    def compile(self, src, out, target, refs=()):
        out = pathlib.Path(out)
        out.parent.mkdir(parents=True, exist_ok=True)
        args = ['dotnet', self.csc, '/nologo', '/target:' + target, '/optimize+', '/deterministic', '/langversion:latest', '/unsafe',
                '/nostdlib', '/noconfig', '/nowarn:1701,1702,1956,8981', '/out:' + str(out), '/pathmap:' + str(pathlib.Path(src).parent) + '=/src',
                '/r:' + str(REFASM / 'mscorlib.dll'), '/r:' + str(REFASM / 'System.dll'), '/r:' + str(REFASM / 'System.Core.dll')]
        for r in refs:
            args.append('/r:' + str(r))
            shutil.copyfile(r, out.parent / pathlib.Path(r).name)
        args.append(str(src))
        p = self.run(args)
        if p.returncode != 0:
            raise SystemExit('csc failed on ' + str(src) + '\n' + p.stdout + p.stderr)
        return out

    def build_stubs(self):
        self.stubs = {}
        for name in ('BepInEx', 'SHCDESE'):
            self.stubs[name] = self.compile(STUBS / (name + '.cs'), self.work / 'stubs' / (name + '.dll'), 'library')

    # ---------------------------------------------------------------- gate
    def gate(self, name, baseline, candidate, allowlist=None, refs=(), decompile=None, extra=()):
        out = self.work / 'reports' / (name + '.json')
        out.parent.mkdir(parents=True, exist_ok=True)
        cmd = ['dotnet', self.tool, '--baseline', baseline, '--candidate', candidate, '--out', out]
        if allowlist:
            cmd += ['--allowlist', allowlist if pathlib.Path(str(allowlist)).is_absolute() else ALLOW / allowlist]
        if refs:
            cmd += ['--refs'] + list(refs)
        if decompile:
            cmd += ['--decompile-diff', decompile]
        cmd += list(extra)
        r = self.run(cmd)
        (self.work / 'reports' / (name + '.log')).write_bytes((r.stdout + r.stderr).encode('utf-8'))
        report = json.loads(out.read_text(encoding='utf-8')) if out.exists() else {}
        return r.returncode, report, out

    def record(self, case, ok, exit_code, report, out, expect, **extra):
        entry = {
            'case': case,
            'ok': bool(ok),
            'expect': expect,
            'exit': exit_code,
            'verdict': report.get('verdict'),
            'baselineSha256': (report.get('baseline') or {}).get('sha256'),
            'candidateSha256': (report.get('candidate') or {}).get('sha256'),
            'unexplained': report.get('unexplainedMembers'),
            'needsReview': [x['member'] for x in report.get('needsReview') or []],
            'counts': (report.get('counts') or {}).get('byClass'),
            'report': str(out),
        }
        if report.get('error'):
            entry['error'] = report['error']
        entry.update(extra)
        self.results.append(entry)
        print(('PASS ' if ok else 'FAIL ') + case + ': ' + str(entry['verdict']) + ' exit ' + str(exit_code)
              + ('' if ok else '  expected ' + expect + ', unexplained ' + json.dumps(entry['unexplained'])
                 + (' error ' + str(report.get('error')) if report.get('error') else '')))
        return entry

    def expect_pass(self, case, baseline, candidate, allowlist=None, refs=(), **extra):
        code, rep, out = self.gate(case, baseline, candidate, allowlist, refs)
        return self.record(case, code == 0 and rep.get('verdict') == 'PASS', code, rep, out, 'PASS', **extra), rep

    @staticmethod
    def statuses_ok(rep, status):
        # status = {"member" or "member|kind": required status}; every matching difference must have it.
        for key, want in (status or {}).items():
            member, _, kind = key.partition('|')
            found = [d for d in rep.get('differences') or [] if d['member'] == member and (not kind or d['kind'] == kind)]
            if not found or any(d['status'] != want for d in found):
                return False
        return True

    def expect_fail(self, case, baseline, candidate, members, allowlist=None, refs=(), status=None, **extra):
        code, rep, out = self.gate(case, baseline, candidate, allowlist, refs)
        got = set(rep.get('unexplainedMembers') or [])
        ok = code == 2 and rep.get('verdict') == 'FAIL' and got == set(members) and self.statuses_ok(rep, status)
        return self.record(case, ok, code, rep, out, 'FAIL naming exactly ' + json.dumps(sorted(members)), **extra), rep

    def expect_error(self, case, baseline, candidate, allowlist=None, extra=(), report_expected=True):
        code, rep, out = self.gate(case, baseline, candidate, allowlist, extra=extra)
        ok = code == 1 and (rep.get('verdict') == 'ERROR' if report_expected else True)
        log = (self.work / 'reports' / (case + '.log')).read_text(encoding='utf-8', errors='replace')
        return self.record(case, ok, code, rep, out, 'ERROR exit 1', error=rep.get('error') or log.strip()[:300])

    # ---------------------------------------------------------------- fixture cases
    def fixture_cases(self):
        base = self.build_fixture('base')
        self.expect_pass('a-identical', base, base)

        rev = self.build_fixture('b1-reordered', order='reverse', pathmap='/elsewhere/')
        entry, rep = self.expect_pass('b1-pathmap-and-reordered-files', base, rev, bytesDiffer=sha256(base) != sha256(rev))
        renamed = [x for x in rep.get('generatedRenames') or [] if x['baseline'] != x['candidate']]
        entry['renamedGeneratedMembers'] = len(renamed)
        entry['typeDefOrderIdentical'] = (rep.get('stats') or {}).get('typeDefOrderIdentical')
        entry['ok'] = entry['ok'] and entry['bytesDiffer'] and len(renamed) > 0 and entry['typeDefOrderIdentical'] is False

        b2 = self.build_fixture('b2-source-revision', revision=REV_B)
        self.expect_fail('b2-source-revision-no-allowlist', base, b2, {'A:assembly'})
        self.expect_pass('b2-source-revision-with-A1', base, b2, allowlist='b2-source-revision.json')

        planted = {
            'c1-constant': {'M:System.Int32 ParityFixture.Alpha::Scale(System.Int32)'},
            'c2-string': {'M:System.String ParityFixture.Alpha::Describe(System.Int32)', 'S:"value="', 'S:"value: "'},
            'c3-call': {'M:System.Int32 ParityFixture.Alpha::Pick(System.Int32,System.Int32)'},
            'c4-added-method': {'M:System.Int32 ParityFixture.Alpha::Added(System.Int32)'},
            'c5-swapped-branch': {'M:System.Int32 ParityFixture.Alpha::Classify(System.Int32,System.Collections.Generic.List`1<System.String>)'},
        }
        built = {}
        for variant, members in planted.items():
            built[variant] = self.build_fixture(variant, variant=variant)
            self.expect_fail(variant, base, built[variant], members)

        cctor = 'M:System.Void ParityFixture.Profile::.cctor()'
        c6 = self.build_fixture('c6-cctor-constants', variant='c6-cctor-constants')
        self.expect_fail('c6-cctor-constants-no-allowlist', base, c6, {cctor})
        self.expect_fail('c6-cctor-constants-A4-outside-hoplite-rejected', base, c6, {cctor}, allowlist='c6-w1.json',
                         status={cctor: 'CLASS-MISMATCH'})
        c7 = self.build_fixture('c7-cctor-literal', variant='c7-cctor-literal')
        self.expect_fail('c7-cctor-literal-A4-rejected', base, c7, {cctor, 'S:"sentinel"', 'S:"Sentinel"'},
                         allowlist='c7-w1-not-constant.json', status={cctor: 'CLASS-MISMATCH'})
        scale = 'M:System.Int32 ParityFixture.Alpha::Scale(System.Int32)'
        self.expect_fail('c1-constant-A1-rejected', base, built['c1-constant'], {scale},
                         allowlist='c1-wrong-class-a1.json', status={scale: 'CLASS-MISMATCH'})
        self.expect_fail('c1-constant-A4-outside-cctor-rejected', base, built['c1-constant'], {scale},
                         allowlist='c1-wrong-class-a4.json', status={scale: 'CLASS-MISMATCH'})

        # c8: changed RVA data. The data field is named by content, so the change shows as one data field
        # removed and one added, plus the .cctor that loads it.
        c8 = self.build_fixture('c8-rva-data', variant='c8-rva-data')
        code, rep, out = self.gate('c8-rva-data', base, c8)
        got = set(rep.get('unexplainedMembers') or [])
        data = [m for m in got if m.startswith('F:<PrivateImplementationDetails>/__StaticArrayInitTypeSize=64 <PrivateImplementationDetails>::<data 64 sha256=')]
        ok = code == 2 and got == set(data) | {'M:System.Void ParityFixture.Alpha::.cctor()'} and len(data) == 2
        self.record('c8-rva-data', ok, code, rep, out, 'FAIL naming Alpha::.cctor and one removed + one added data field')

        a1 = self.build_fixture('a1-version', variant='a1-version', props=['-p:Version=1.2.4'])
        self.expect_fail('a1-version-no-allowlist', base, a1, {
            'A:assembly', 'F:System.String ParityFixture.Alpha::Version',
            'M:System.String ParityFixture.Alpha::Describe(System.Int32)', 'S:" v1.2.3"', 'S:" v1.2.4"'})
        entry, rep = self.expect_pass('a1-version-with-A1', base, a1, allowlist='a1-version.json')
        entry['ok'] = entry['ok'] and not rep.get('unusedAllowlistEntries')
        self.expect_fail('a1-version-undeclared-rejected', base, a1, {
            'A:assembly', 'F:System.String ParityFixture.Alpha::Version',
            'M:System.String ParityFixture.Alpha::Describe(System.Int32)', 'S:" v1.2.3"', 'S:" v1.2.4"'},
            allowlist='a1-version-undeclared.json', status={'A:assembly': 'CLASS-MISMATCH'})

        d = self.build_fixture('d-ordinals', variant='d-ordinals')
        entry, rep = self.expect_pass('d-lambda-display-class-ordinals', base, d, bytesDiffer=sha256(base) != sha256(d))
        renamed = [x for x in rep.get('generatedRenames') or [] if x['baseline'] != x['candidate']]
        entry['renamedGeneratedMembers'] = len(renamed)
        entry['renamedExamples'] = renamed[:8]
        entry['ok'] = entry['ok'] and entry['bytesDiffer'] and len(renamed) >= 5

        entry, rep = self.expect_pass('allowlist-unused-entry-warns', base, base, allowlist='unused.json')
        entry['unused'] = rep.get('unusedAllowlistEntries')
        entry['ok'] = entry['ok'] and len(rep.get('unusedAllowlistEntries') or []) == 1
        self.expect_error('allowlist-wildcard-rejected', base, base, allowlist='invalid-wildcard.json')
        self.expect_error('allowlist-empty-pin-rejected', base, base, allowlist='invalid-empty-pin.json')

        # A7: a dependency reference version, declared per assembly name (a rebuild against the installed SE).
        a7 = self.mutate(base, self.work / 'mutated' / 'a7-ref-version' / 'ParityFixture.dll', 'set-ref-version', 'mscorlib', '4.0.0.1')
        self.expect_fail('a7-ref-version-no-allowlist', base, a7, {'R:mscorlib'})
        entry, rep = self.expect_pass('a7-ref-version-with-A7', base, a7, allowlist='a7-ref-version.json')
        entry['ok'] = entry['ok'] and not rep.get('unusedAllowlistEntries')
        self.expect_fail('a7-ref-version-undeclared-rejected', base, a7, {'R:mscorlib'}, allowlist='a7-ref-undeclared.json',
                         status={'R:mscorlib': 'CLASS-MISMATCH'})
        a7t = self.mutate(base, self.work / 'mutated' / 'a7-ref-token' / 'ParityFixture.dll', 'set-ref-version', 'mscorlib', '4.0.0.1', '0011223344556677')
        self.expect_fail('a7-ref-token-change-rejected', base, a7t, {'R:mscorlib'}, allowlist='a7-ref-version.json',
                         status={'R:mscorlib': 'CLASS-MISMATCH'})
        self.expect_error('allowlist-dependency-same-version-rejected', base, base, allowlist='invalid-dependency-same.json')
        self.expect_error('allowlist-plugin-mismatch-rejected', base, base, allowlist='invalid-plugin.json')
        self.expect_error('cli-empty-pin-rejected', base, base, extra=['--baseline-sha256', ''], report_expected=False)
        self.expect_error('cli-prefix-pin-rejected', base, base, extra=['--baseline-sha256', sha256(base)[:8]], report_expected=False)
        code, rep, out = self.gate('cli-full-pin-accepted', base, base, extra=['--baseline-sha256', sha256(base), '--candidate-sha256', sha256(base)])
        self.record('cli-full-pin-accepted', code == 0 and rep.get('verdict') == 'PASS', code, rep, out, 'PASS')
        # --decompile-diff is informational: its failure is recorded and never changes the verdict.
        blocker = self.work / 'not-a-folder.txt'
        blocker.write_bytes(b'x')
        code, rep, out = self.gate('decompile-failure-keeps-verdict', base, built['c1-constant'], decompile=blocker / 'sub')
        ok = code == 2 and rep.get('verdict') == 'FAIL' and bool((rep.get('decompileDiff') or {}).get('error'))
        self.record('decompile-failure-keeps-verdict', ok, code, rep, out, 'FAIL exit 2 with decompileDiff.error set')

        # PID: an injector-style copy of <PrivateImplementationDetails> under another name is the same class.
        pid = self.mutate(base, self.work / 'mut' / 'pid-renamed' / 'ParityFixture.dll', 'rename-pid', '<ParityFixture.PrivateImplementationDetails>')
        entry, rep = self.expect_pass('pid-renamed-is-equal', base, pid)
        entry['differences'] = len(rep.get('differences') or [])
        entry['ok'] = entry['ok'] and entry['differences'] == 0

        # A5: injector leftovers.
        nol = self.build_fixture('a5-no-leftovers', variant='a5-no-leftovers')
        leftovers = {'T:ParityFixture.CompilerMetadata.EmbeddedAttribute', 'T:ParityFixture.CompilerMetadata.RefSafetyRulesAttribute'}
        self.expect_fail('a5-leftovers-no-allowlist', base, nol, leftovers)
        self.expect_pass('a5-leftovers-with-A5', base, nol, allowlist='a5-leftovers.json')
        used = self.build_fixture('a5-used', variant='a5-used')
        self.expect_fail('a5-referenced-leftover-rejected', used, nol,
                         {'T:ParityFixture.CompilerMetadata.EmbeddedAttribute', 'T:ParityFixture.Marked'}, allowlist='a5-leftovers.json',
                         status={'T:ParityFixture.CompilerMetadata.EmbeddedAttribute': 'CLASS-MISMATCH',
                                 'T:ParityFixture.CompilerMetadata.RefSafetyRulesAttribute': 'ALLOWED'})
        acc = self.mutate(base, self.work / 'mut' / 'accessor' / 'ParityFixture.dll', 'strip-accessor-metadata', 'ParityFixture.Frame', 'Slot')
        self.expect_fail('a5-accessor-no-allowlist', base, acc,
                         {'M:System.Int32 ParityFixture.Frame::get_Slot()', 'F:System.Int32 ParityFixture.Frame::<Slot>k__BackingField'})
        self.expect_pass('a5-accessor-with-A5', base, acc, allowlist='a5-accessor.json')
        w1 = self.mutate(base, self.work / 'mut' / 'wrong1' / 'ParityFixture.dll', 'strip-compiler-generated', 'ParityFixture.Beta', 'add_Changed')
        w2 = self.mutate(w1, self.work / 'mut' / 'wrong2' / 'ParityFixture.dll', 'strip-initonly', 'ParityFixture.Alpha', 'Table')
        self.expect_fail('a5-wrong-shapes-rejected', base, w2,
                         {'M:System.Void ParityFixture.Beta::add_Changed(System.EventHandler)', 'F:System.Int32[] ParityFixture.Alpha::Table'},
                         allowlist='a5-wrong.json',
                         status={'M:System.Void ParityFixture.Beta::add_Changed(System.EventHandler)': 'CLASS-MISMATCH',
                                 'F:System.Int32[] ParityFixture.Alpha::Table': 'CLASS-MISMATCH'})

        # A6: the patch shapes, produced by the same IL edits as Graft.cs and the quiet recipe.
        pre = self.build_fixture('a6-pregraft', variant='a6-pregraft')
        p1 = self.mutate(pre, self.work / 'mut' / 'a6-1' / 'ParityFixture.dll', 'graft-resolve', 'ParityFixture.Shapes')
        p2 = self.mutate(p1, self.work / 'mut' / 'a6-2' / 'ParityFixture.dll', 'graft-standing', 'ParityFixture.Shapes')
        p3 = self.mutate(p2, self.work / 'mut' / 'a6-3' / 'ParityFixture.dll', 'remove-call-keep-args', 'ParityFixture.Shapes', 'Drive', 'Invoke')
        patched = self.mutate(p3, self.work / 'mut' / 'a6-patched' / 'ParityFixture.dll', 'remove-call-keep-args', 'ParityFixture.Shapes', 'DriveEffect', 'Invoke')
        self.expect_fail('a6-patched-vs-natural-no-allowlist', patched, base, SHAPES)
        entry, rep = self.expect_pass('a6-patched-vs-natural-with-A6', patched, base, allowlist='a6-shapes.json')
        entry['shapeNotes'] = {d['member']: d.get('shapeNotes') for d in rep.get('differences') or []}
        wrong = self.build_fixture('a6-natural-wrong', variant='a6-natural-wrong')
        self.expect_fail('a6-wrong-folds-rejected', patched, wrong, SHAPES_WRONG, allowlist='a6-shapes.json',
                         status={m: 'CLASS-MISMATCH' for m in SHAPES_WRONG})

    # ---------------------------------------------------------------- adversarial review regression cases
    def adversarial_cases(self):
        for case in sorted(p for p in ADVERSARIAL.iterdir() if p.is_dir()):
            exp = json.loads((case / 'expect.json').read_text(encoding='utf-8'))
            asm, target = exp['assembly'], exp['target']
            ext = '.exe' if target == 'exe' else '.dll'
            refs = [self.stubs[r] for r in exp.get('refs', [])]
            root = self.work / 'adv' / case.name
            b = self.compile(case / 'base.cs', root / 'base' / (asm + ext), target, refs)
            if (case / 'mutate.txt').exists():
                for r in refs:
                    (root / 'cand').mkdir(parents=True, exist_ok=True)
                    shutil.copyfile(r, root / 'cand' / pathlib.Path(r).name)
                c = self.mutate(b, root / 'cand' / (asm + ext), *(case / 'mutate.txt').read_text(encoding='utf-8').split())
            else:
                c = self.compile(case / 'cand.cs', root / 'cand' / (asm + ext), target, refs)
            allow = case / 'allow.json' if (case / 'allow.json').exists() else None
            name = 'adv-' + case.name
            code, rep, out = self.gate(name, b, c, allow)
            got = set(rep.get('unexplainedMembers') or [])
            review = set(x['member'] for x in rep.get('needsReview') or [])
            ok = (code == exp['exit'] and rep.get('verdict') == exp['verdict'] and got == set(exp.get('unexplained', []))
                  and review == set(exp.get('needsReview', [])) and self.statuses_ok(rep, exp.get('status')))
            self.record(name, ok, code, rep, out, exp['verdict'] + ' exit ' + str(exp['exit']) + ' ' + json.dumps(sorted(exp.get('unexplained', []))),
                        finding=exp.get('finding'))
            if case.name == 'fp14-a3-any-body' and rep.get('needsReview'):
                self.pinned_review(b, c, rep)

    def pinned_review(self, b, c, rep):
        # A3 that the machine cannot verify passes only when the entry pins the exact reviewed difference.
        member = rep['needsReview'][0]['member']
        sha = rep['needsReview'][0]['diffSha256']
        base_allow = json.loads((ADVERSARIAL / 'fp14-a3-any-body' / 'allow.json').read_text(encoding='utf-8'))
        for label, pin, want in (('pinned', sha, 'PASS'), ('pin-mismatch', '0' * 64, 'REVIEW')):
            al = json.loads(json.dumps(base_allow))
            al['entries'][0]['reviewedDiffSha256'] = pin
            path = self.work / 'adv' / ('fp14-' + label + '.json')
            write_json(path, al)
            code, r2, out = self.gate('adv-fp14-a3-' + label, b, c, path)
            reviewed = [x['member'] for x in r2.get('humanReviewed') or []]
            ok = r2.get('verdict') == want and code == (0 if want == 'PASS' else 3) and (reviewed == [member] if want == 'PASS' else not reviewed)
            self.record('adv-fp14-a3-' + label, ok, code, r2, out, want + (' with 1 human-reviewed difference' if want == 'PASS' else ''),
                        humanReviewed=reviewed)

    # ---------------------------------------------------------------- real Units cases
    def units_refs(self):
        g = self.game
        refs = [g / 'Stronghold Crusader Definitive Edition_Data' / 'Managed', g / 'BepInEx' / 'core', g / 'BepInEx' / 'plugins' / '000shcdese']
        return [str(p) for p in refs if p.is_dir()]

    def find_by_sha(self, sha, preferred=(), name='ByzantineUnits.dll'):
        candidates = [pathlib.Path(p) for p in preferred]
        for sub in ('plugins_archive', 'plugins'):
            root = self.game / 'BepInEx' / sub
            if root.is_dir():
                candidates += sorted(root.rglob(name))
        for p in candidates:
            if p.is_file() and sha256(p).startswith(sha):
                return p
        return None

    def missing(self, case, what):
        self.results.append({'case': case, 'ok': False, 'detail': what + ' not found by SHA-256'})
        print('FAIL ' + case + ': ' + what + ' not found')

    def units_cases(self):
        g = self.game
        refs = self.units_refs()
        installed = g / 'BepInEx' / 'plugins' / 'ByzantineUnits' / 'ByzantineUnits.dll'
        if installed.is_file():
            self.expect_pass('a-units-installed-identical', installed, installed, refs=refs, installedSha256=sha256(installed))

        repro = self.work / 'repro66'
        r = self.run([sys.executable, '-I', REPRO66, repro])
        (self.work / 'repro66.log').write_bytes((r.stdout + r.stderr).encode('utf-8'))
        da5 = repro / 'src' / 'runtime' / 'units' / 'bin' / 'Release' / 'net481' / 'ByzantineUnits.dll'
        if r.returncode != 0 or not da5.is_file() or sha256(da5) != DA5:
            self.results.append({'case': 'repro66-da5e9f37', 'ok': False, 'detail': r.stdout + r.stderr})
            print('FAIL repro66 did not reproduce da5e9f37')
            return
        self.results.append({'case': 'repro66-da5e9f37', 'ok': True, 'sha256': DA5, 'path': str(da5), 'sdk': self.sdk})
        print('PASS repro66-da5e9f37: ' + DA5[:16])

        # b-units: same recipe, other SourceRevisionId and PathMap, files renamed so the glob compiles them
        # in reverse order (TypeDef order then differs, asserted from the report).
        broot = self.work / 'units-b'
        shutil.copytree(repro / 'src', broot / 'src', ignore=shutil.ignore_patterns('bin', 'obj'))
        usrc = broot / 'src' / 'runtime' / 'units' / 'src'
        names = sorted(p.name for p in usrc.glob('*.cs'))
        for i, n in enumerate(reversed(names)):
            (usrc / n).rename(usrc / ('%03d_%s' % (i, n)))
        r = self.run(['dotnet', 'build', broot / 'src' / 'runtime' / 'units' / 'ByzantineUnits.csproj', '-c', 'Release', '-nologo', '-v', 'q',
                      '-p:GameDir=' + str(g), '-p:SourceRevisionId=' + REV_UNITS_B, '-p:ContinuousIntegrationBuild=true',
                      '-p:PathMap=' + str(broot) + '=/rebuilt/'])
        (broot / 'build.log').write_bytes((r.stdout + r.stderr).encode('utf-8'))
        ub = broot / 'src' / 'runtime' / 'units' / 'bin' / 'Release' / 'net481' / 'ByzantineUnits.dll'
        if r.returncode != 0 or not ub.is_file():
            self.results.append({'case': 'b-units-rebuild', 'ok': False, 'detail': 'build failed, see ' + str(broot / 'build.log')})
            print('FAIL b-units rebuild')
        else:
            differ = sha256(ub) != DA5
            self.expect_fail('b-units-no-allowlist', da5, ub, {'A:assembly'}, refs=refs, bytesDiffer=differ)
            entry, rep = self.expect_pass('b-units-with-A1', da5, ub, allowlist='units-source-revision.json', refs=refs, bytesDiffer=differ)
            renamed = [x for x in rep.get('generatedRenames') or [] if x['baseline'] != x['candidate']]
            entry['renamedGeneratedMembers'] = len(renamed)
            entry['typeDefOrderIdentical'] = (rep.get('stats') or {}).get('typeDefOrderIdentical')
            entry['ok'] = entry['ok'] and differ and entry['typeDefOrderIdentical'] is False

        # e: attribution of the first IL layers. da5e9f37 -> eb57a0a5 must FAIL naming L1 + L2 exactly.
        eb5 = self.find_by_sha(EB5, [g / 'BepInEx' / 'plugins_archive' / 'abi-migration-20261011-131029' / 'BepInEx' / 'plugins' / 'ByzantineUnits' / 'ByzantineUnits.dll'])
        if eb5 is None:
            self.missing('e-attribution-da5e9f37-eb57a0a5', 'eb57a0a5')
        else:
            self.attribution('e-attribution-da5e9f37-eb57a0a5', da5, eb5, L1_METHODS | L2_METHODS, L1_TYPES, refs,
                             decompile=self.work / 'e-decompile')
            q6e = self.find_by_sha(Q6E, [pathlib.Path(r'C:\CodexArtWork\vanguard-game-r137-runtime\ByzantineUnits.dll'),
                                         pathlib.Path(r'C:\CodexArtWork\vanguard-game-r137-runtime_sentinel_r80\quiet_baseline.dll')])
            if q6e is not None:
                self.attribution('e2-L1-da5e9f37-6e80b9c7', da5, q6e, L1_METHODS, L1_TYPES, refs)
                self.attribution('e3-L2-6e80b9c7-eb57a0a5', q6e, eb5, L2_METHODS, set(), refs)
            else:
                self.results.append({'case': 'e2/e3 (optional)', 'ok': True, 'skipped': '6e80b9c7 not found outside git; layer split not run'})

            # f1: the quiet recipe's Drive shape on the real eb57a0a5. The loads + pops are removed in IL (what a
            # source fold compiles to); A6 must verify it and name what it dropped.
            stripped = self.mutate(eb5, self.work / 'mut' / 'eb5-drive' / 'ByzantineUnits.dll', 'strip-dead-loads',
                                   'ByzantineUnits.VanguardPitchScoop', 'Drive', refs=refs)
            self.expect_fail('f1-real-drive-no-allowlist', eb5, stripped, {DRIVE}, refs=refs)
            al = self.work / 'allow-f1.json'
            write_json(al, {'schema': 'paritygate-allowlist/2', 'plugin': 'ByzantineUnits', 'baselineSha256': EB5, 'entries': [
                {'member': DRIVE, 'kind': 'method-body', 'class': 'A6', 'reason': 'quiet recipe remove-call left the SoundAt argument loads and five pops'}]})
            entry, rep = self.expect_pass('f1-real-drive-with-A6', eb5, stripped, al, refs=refs)
            entry['shapeNotes'] = next((d.get('shapeNotes') for d in rep.get('differences') or []), None)

        # f2: the heraldry graft shapes on the real d94b66b9, against what the C# fold compiles to.
        d94 = self.find_by_sha(D94)
        if d94 is None:
            self.missing('f2-real-heraldry', 'd94b66b9')
        else:
            nat = self.mutate(d94, self.work / 'mut' / 'd94-natural' / 'ByzantineUnits.dll', 'naturalize-heraldry', refs=refs)
            self.expect_fail('f2-real-heraldry-no-allowlist', d94, nat, HERALDRY_METHODS, refs=refs)
            al = self.work / 'allow-f2.json'
            write_json(al, {'schema': 'paritygate-allowlist/2', 'plugin': 'ByzantineUnits', 'baselineSha256': sha256(d94), 'entries': [
                {'member': m, 'kind': 'method-body', 'class': 'A6', 'reason': 'heraldry Graft.cs sprite/standing shape'} for m in sorted(HERALDRY_METHODS)]})
            entry, rep = self.expect_pass('f2-real-heraldry-with-A6', d94, nat, al, refs=refs)
            entry['shapeNotes'] = {d['member']: d.get('shapeNotes') for d in rep.get('differences') or []}
            direct = self.mutate(d94, self.work / 'mut' / 'd94-direct' / 'ByzantineUnits.dll', 'naturalize-heraldry', 'direct', refs=refs)
            sbs = [m for m in HERALDRY_METHODS if '::SetBodySpriteHook(' in m][0]
            self.expect_fail('f2-real-heraldry-reordered-fold-rejected', d94, direct, {sbs}, al, refs=refs, status={sbs: 'CLASS-MISMATCH'})

        # f3: the two <PrivateImplementationDetails> classes of the installed Units DLL, one renamed.
        u178 = self.find_by_sha(U178)
        if u178 is None:
            self.missing('f3-real-pid', '178aedb3')
        else:
            pid = self.mutate(u178, self.work / 'mut' / 'u178-pid' / 'ByzantineUnits.dll', 'rename-pid', '<Probe.PrivateImplementationDetails>', refs=refs)
            entry, rep = self.expect_pass('f3-real-pid-renamed-is-equal', u178, pid, refs=refs)
            entry['differences'] = len(rep.get('differences') or [])
            entry['ok'] = entry['ok'] and entry['differences'] == 0
            self.ported_head(u178, refs)

        # f5: the L6 FrameArt getters of the real ce2c5759 keep [CompilerGenerated] and an InitOnly backing field,
        # which a C# 'field' getter does not have. A5 must accept exactly that.
        ce2 = self.find_by_sha(CE2)
        if ce2 is None:
            self.missing('f5-real-frameart-accessors', 'ce2c5759')
        else:
            m1 = self.mutate(ce2, self.work / 'mut' / 'ce2-sprite' / 'ByzantineUnits.dll', 'strip-accessor-metadata', 'ByzantineUnits.FrameArt', 'Sprite', refs=refs)
            m2 = self.mutate(m1, self.work / 'mut' / 'ce2-chop' / 'ByzantineUnits.dll', 'strip-accessor-metadata', 'ByzantineUnits.FrameArt', 'ChopMaterials', refs=refs)
            self.expect_fail('f5-real-frameart-accessors-no-allowlist', ce2, m2, set(FRAMEART), refs=refs)
            al = self.work / 'allow-f5.json'
            write_json(al, {'schema': 'paritygate-allowlist/2', 'plugin': 'ByzantineUnits', 'baselineSha256': sha256(ce2), 'entries': [
                {'member': m, 'kind': k, 'class': 'A5', 'reason': 'startup-art patch left the auto-property metadata'} for m, k in FRAMEART.items()]})
            self.expect_pass('f5-real-frameart-accessors-with-A5', ce2, m2, al, refs=refs)

        # f4: the review's real false pass: Roster's BepInDependency minimum version under one A1 entry.
        roster = g / 'BepInEx' / 'plugins' / 'ByzantineRosterBalance' / 'ByzantineRosterBalance.dll'
        if roster.is_file():
            bad = self.mutate(roster, self.work / 'mut' / 'roster' / 'ByzantineRosterBalance.dll', 'replace-attr-string', '0.2.0=9.9.9', refs=refs)
            al = self.work / 'allow-f4.json'
            write_json(al, {'schema': 'paritygate-allowlist/2', 'plugin': 'ByzantineRosterBalance', 'entries': [
                {'member': 'T:ByzantineStats.RosterBalancePlugin', 'kind': 'custom-attribute', 'class': 'A1', 'reason': 'BepInPlugin version'}]})
            self.expect_fail('f4-real-roster-dependency-version-rejected', roster, bad, {'T:ByzantineStats.RosterBalancePlugin'}, al, refs=refs,
                             status={'T:ByzantineStats.RosterBalancePlugin': 'CLASS-MISMATCH'}, rosterSha256=sha256(roster))

    def ported_head(self, u178, refs):
        # PLAN.md G1 self-test 3: ported-HEAD source (port214.py) against the installed 178aedb3 FAILs with the
        # known 31-type gap (207 TypeDefs vs 176), and the only type the port adds is the legacy GoodsMatch
        # display class.
        root = self.work / 'port'
        raw = subprocess.check_output(['git', 'archive', '--format=tar', PORT_COMMIT, '--', 'runtime/units', 'runtime/shared', 'runtime/fire-siphoner-flame'],
                                      cwd=str(REPO), creationflags=LOW)
        with tarfile.open(fileobj=io.BytesIO(raw)) as t:
            t.extractall(root, filter='data')
        r = self.run([sys.executable, '-I', PORT214, root / 'runtime' / 'units' / 'src'])
        (self.work / 'port214.log').write_bytes((r.stdout + r.stderr).encode('utf-8'))
        if r.returncode != 0:
            self.results.append({'case': 'g-ported-head', 'ok': False, 'detail': 'port214.py failed: ' + r.stdout + r.stderr})
            print('FAIL g-ported-head: port214.py')
            return
        r = self.run(['dotnet', 'build', root / 'runtime' / 'units' / 'ByzantineUnits.csproj', '-c', 'Release', '-nologo', '-v', 'q',
                      '-p:GameDir=' + str(self.game), '-p:SourceRevisionId=' + PORT_COMMIT, '-p:ContinuousIntegrationBuild=true',
                      '-p:PathMap=' + str(root) + '=/_/'])
        (root / 'build.log').write_bytes((r.stdout + r.stderr).encode('utf-8'))
        dll = root / 'runtime' / 'units' / 'bin' / 'Release' / 'net481' / 'ByzantineUnits.dll'
        if r.returncode != 0 or not dll.is_file():
            self.results.append({'case': 'g-ported-head', 'ok': False, 'detail': 'build failed, see ' + str(root / 'build.log')})
            print('FAIL g-ported-head: build')
            return
        code, rep, out = self.gate('g-ported-head-vs-178aedb3', u178, dll, refs=refs)
        st = rep.get('stats') or {}
        added = sorted(d['member'] for d in rep.get('differences') or [] if d['kind'] == 'type-added')
        ok = (code == 2 and rep.get('verdict') == 'FAIL' and st.get('baselineTypeDefs') == 207 and st.get('candidateTypeDefs') == 176
              and added == ['T:ByzantineUnits.GarrisonReceiptBridge/<GoodsMatch>c__DisplayClass#+0'])
        self.record('g-ported-head-vs-178aedb3', ok, code, rep, out, 'FAIL, 207 vs 176 TypeDefs, only added type the GoodsMatch display class',
                    candidateSha256Port=sha256(dll), typeDefs=[st.get('baselineTypeDefs'), st.get('candidateTypeDefs')],
                    canonicalTypes=[st.get('baselineTypes'), st.get('candidateTypes')], addedTypes=added)

    def attribution(self, case, baseline, candidate, methods, types, refs, decompile=None):
        code, rep, out = self.gate(case, baseline, candidate, refs=refs, decompile=decompile)
        diffs = [d for d in rep.get('differences') or [] if d['status'] != 'ALLOWED']
        got_methods, got_types, other, literal_users = set(), set(), [], set()
        for d in diffs:
            m = d['member']
            if m.startswith('M:'):
                got_methods.add(type_and_name(m))
            elif m.startswith('T:'):
                got_types.add(m[2:])
            elif m.startswith('S:'):
                lines = (d.get('baseline') or []) + (d.get('candidate') or [])
                literal_users |= {type_and_name(x[len('used by '):]) for x in lines if x.startswith('used by M:')}
            else:
                other.append(m + ' (' + d['kind'] + ')')
        # A literal difference is attributed when every method using it is an expected method or lives in
        # an expected (added) type.
        stray_literals = sorted(u for u in literal_users if u not in methods and u.split('::')[0] not in types)
        ok = (code == 2 and got_methods == methods and got_types == types and not other and not stray_literals)
        self.record(case, ok, code, rep, out, 'FAIL naming exactly ' + json.dumps(sorted(methods | types)),
                    expectedMethods=sorted(methods), expectedTypes=sorted(types),
                    missing=sorted((methods - got_methods) | (types - got_types)),
                    extra=sorted((got_methods - methods) | (got_types - types)) + other + stray_literals,
                    literalUsers=sorted(literal_users),
                    diffLines={d['member']: d['detail'] for d in diffs if d['kind'] == 'method-body'},
                    decompileDiff=rep.get('decompileDiff') and {k: rep['decompileDiff'].get(k) for k in ('changedFiles', 'onlyBaseline', 'onlyCandidate', 'identicalFiles', 'error')})


def type_and_name(key):
    # "M:Ret Ns.Type::Name(args)" -> "Ns.Type::Name"
    body = key[2:] if key[1] == ':' else key
    left, _, right = body.partition('::')
    decl = left.rsplit(' ', 1)[-1]
    return decl + '::' + right.split('(', 1)[0]


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--work', help='fresh folder for builds and reports (default: new folder under %%TEMP%%)')
    ap.add_argument('--game', default=DEFAULT_GAME, help='game folder, read only (Units cases)')
    ap.add_argument('--skip-units', action='store_true', help='fixture and adversarial cases only')
    ap.add_argument('--skip-fixtures', action='store_true', help='real Units cases only')
    args = ap.parse_args()
    if args.work:
        work = pathlib.Path(args.work).resolve()
        if work.exists() and any(work.iterdir()):
            raise SystemExit('--work must be a new or empty folder (nothing is ever deleted): ' + str(work))
        work.mkdir(parents=True, exist_ok=True)
    else:
        work = pathlib.Path(tempfile.mkdtemp(prefix='paritygate-selftest-'))
    print('work folder: ' + str(work))
    t = SelfTest(work, None if args.skip_units else args.game)
    t.pin_sdk()
    t.build_tool()
    if not args.skip_fixtures:
        t.build_stubs()
        t.fixture_cases()
        t.adversarial_cases()
    if t.game and t.game.is_dir():
        t.units_cases()
    else:
        t.results.append({'case': 'units cases', 'ok': True, 'skipped': 'game folder not present or --skip-units'})
    summary = {
        'tool': 'ParityGate selftest/2',
        'work': str(work),
        'sdk': t.sdk,
        'paritygateSourceSha256': source_digest(),
        'paritygateDllSha256': sha256(t.tool),
        'passed': sum(1 for r in t.results if r['ok']),
        'failed': sum(1 for r in t.results if not r['ok']),
        'results': t.results,
    }
    write_json(work / 'selftest-summary.json', summary)
    print('summary: ' + str(work / 'selftest-summary.json'))
    print('%d passed, %d failed' % (summary['passed'], summary['failed']))
    return 0 if summary['failed'] == 0 else 1


if __name__ == '__main__':
    sys.exit(main())
