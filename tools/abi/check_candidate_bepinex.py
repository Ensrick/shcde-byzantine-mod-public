"""Compatibility gate for a BepInEx update, run BEFORE the new BepInEx core touches the game.

    py -3 tools/abi/check_candidate_bepinex.py --game <game dir> --candidate-core <staged .../BepInEx/core>
                                               [--json <report>]

AUDIT_2026-10-08.md D6 / incident finding 11: BepInEx 5.4.23.4 -> 5.4.23.5 was swapped into the shared
game at 07:48 on 2026-10-08 by an untracked script, with no compatibility check. Every plugin, the Script
Extender itself and every preloader patcher are compiled against BepInEx's core assemblies (BepInEx.dll,
0Harmony, MonoMod, Mono.Cecil), so a core update is a binary dependency change exactly like an SE update.

The gate runs AbiCheck twice over every managed assembly under BepInEx/plugins (the Script Extender
included) and BepInEx/patchers: once against the installed core (baseline) and once with the candidate
core substituted (--core-dir). A reference that resolves with the installed core but not with the
candidate is a NEW break and fails the gate. References that fail with both (libraries in the SE bundle
that name framework assemblies the game does not ship, a plugin already broken for another reason) are
listed as pre-existing: they do not block a BepInEx update and belong to their owners.

Not covered: the doorstop loader (winhttp.dll, doorstop_config.ini), the preloader's behaviour and any
runtime semantics. Those remain the author's launch (DEPENDENCY_MAINTENANCE.md).

Exit 0 = no new break; 2 = new breaks (each named with the plugin methods that use it); 1 = usage or
tool failure. Nothing in the game is written.
"""
import argparse, hashlib, json, re, subprocess, sys, tempfile
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
TOOLS = REPO / 'tools' / 'abi'


def run(cmd):
    return subprocess.run(cmd, capture_output=True, text=True, encoding='utf-8', errors='replace')


def built(tool):
    dll = TOOLS / tool / 'bin' / 'Release' / 'net9.0' / (tool + '.dll')
    p = run(['dotnet', 'build', str(TOOLS / tool / (tool + '.csproj')), '-c', 'Release', '-nologo', '-v', 'q'])
    if p.returncode != 0:
        raise SystemExit('build failed for ' + tool + ':\n' + p.stdout[-2000:])
    return dll


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest().upper()


def key(path, problem):
    """The reference itself, without AbiCheck's diagnostic suffixes ("[now: ...]", "(why)"), which can
    differ between two runs for the same missing reference."""
    m = problem['Member']
    scope = ''
    if m.startswith('['):
        scope, m = m.split(']', 1)
        scope += ']'
    return (path, problem['Kind'], scope + re.split(r' \(| \[', m, maxsplit=1)[0])


def abicheck(dll, game, targets, report, core=None):
    cmd = ['dotnet', str(dll), '--game', str(game), '--quiet', '--json', str(report)] + [x for t in targets for x in ('--plugin', str(t))]
    if core:
        cmd += ['--core-dir', str(core)]
    c = run(cmd)
    if c.returncode not in (0, 2) or not report.exists():
        raise SystemExit('AbiCheck failed (exit %d):\n%s\n%s' % (c.returncode, c.stdout[-1500:], c.stderr[-1500:]))
    data = json.loads(report.read_text(encoding='utf-8'))
    found = {}
    for p in data['Plugins']:
        for e in p.get('Errors') or []:
            found[key(p['Path'], e)] = e
    return data, found


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--game', required=True)
    ap.add_argument('--candidate-core', required=True)
    ap.add_argument('--json')
    a = ap.parse_args()
    game = Path(a.game).resolve()
    installed = game / 'BepInEx' / 'core'
    candidate = Path(a.candidate_core).resolve()
    if not (candidate / 'BepInEx.dll').exists():
        raise SystemExit('candidate core folder has no BepInEx.dll: ' + str(candidate))
    if not (installed / 'BepInEx.dll').exists():
        raise SystemExit('no installed BepInEx core at ' + str(installed))
    dirty = run(['git', '-C', str(REPO), 'status', '--porcelain', '--', 'tools/abi']).stdout.strip()
    if dirty:
        raise SystemExit('REFUSED: tools/abi has uncommitted changes; the gate runs only committed tools:\n' + dirty)
    tools_commit = run(['git', '-C', str(REPO), 'log', '-1', '--format=%H', '--', 'tools/abi']).stdout.strip()
    print('gate tools commit ' + tools_commit)
    print('installed BepInEx.dll ' + sha(installed / 'BepInEx.dll')[:16] + '; candidate ' + sha(candidate / 'BepInEx.dll')[:16])

    targets = [p for p in (game / 'BepInEx' / 'plugins', game / 'BepInEx' / 'patchers') if p.exists()]
    dll = built('AbiCheck')
    work = Path(tempfile.mkdtemp(prefix='bepinex-gate-'))
    base, base_err = abicheck(dll, game, targets, work / 'baseline.json')
    cand, cand_err = abicheck(dll, game, targets, work / 'candidate.json', candidate)
    new = sorted(k for k in cand_err if k not in base_err)
    fixed = sorted(k for k in base_err if k not in cand_err)
    pre = sorted(k for k in cand_err if k in base_err)

    print('assemblies checked: %d (plugins, Script Extender bundle, patchers)' % cand['Summary']['Targets'])
    if pre:
        print('pre-existing unresolved references (same with the installed core, not caused by this candidate): %d in %d assemblies'
              % (len(pre), len({k[0] for k in pre})))
        for path in sorted({k[0] for k in pre}):
            print('  ' + path + ': ' + str(sum(1 for k in pre if k[0] == path)))
    if fixed:
        print('resolved by the candidate: %d references' % len(fixed))
    for k in new:
        e = cand_err[k]
        print('NEW  %s  %s: %s' % (k[0], e['Kind'], e['Member']))
        for u in (e.get('UsedBy') or [])[:4]:
            print('       used by ' + u)
    if a.json:
        out = {'tool': 'check_candidate_bepinex/1', 'toolsCommit': tools_commit, 'game': str(game),
               'installedCoreSha256': sha(installed / 'BepInEx.dll'), 'candidateCore': str(candidate),
               'candidateCoreSha256': sha(candidate / 'BepInEx.dll'), 'targets': cand['Summary']['Targets'],
               'new': [{'path': k[0], 'kind': k[1], 'reference': k[2], 'usedBy': cand_err[k].get('UsedBy')} for k in new],
               'preExisting': [{'path': k[0], 'kind': k[1], 'reference': k[2]} for k in pre],
               'resolvedByCandidate': [{'path': k[0], 'kind': k[1], 'reference': k[2]} for k in fixed]}
        Path(a.json).write_text(json.dumps(out, indent=1), encoding='utf-8')
    print('GATE ' + ('FAIL: the candidate BepInEx core breaks %d reference(s) that link today; do not install it.' % len(new) if new
                     else 'PASS: nothing that links against the installed BepInEx core stops linking with the candidate.'))
    sys.exit(2 if new else 0)


if __name__ == '__main__':
    main()
