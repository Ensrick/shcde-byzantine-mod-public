"""Compatibility gate for a Script Extender update, run BEFORE the new SE touches the game.

    py -3 tools/abi/check_candidate_se.py --game <game dir> --candidate-se <staged .../BepInEx/plugins/000shcdese>
                                          [--bundle <dependent bundle dir>] [--json <report>]

Incident 2026-10-08 (docs/incidents/2026-10-08_SE_2.14_ABI_BREAK.md): the official SE 2.14.0 bundle
was installed because it was current, without checking that the installed plugins still linked
against it; seven did not. This gate answers that question offline for the exact candidate:

1. AbiCheck over every installed plugin against the candidate SE (with the currently installed SE as
   the baseline): every type/field/method reference must resolve, and no plugin native site may
   collide with a hook the candidate SE adds (pre-existing collisions are reported, not blocking).
   A dependent bundle (install_abi_migration.py layout: migrated DLLs + receipts, new-files.json)
   is checked in place of the files it replaces, so an SE update and the plugin fixes it needs can be
   validated and installed as one transaction.
2. The ByzantineSdk reflection/RVA contracts against the candidate (AbiTests sdk-contracts), when the
   SDK is installed or in the bundle.

Exit 0 = the candidate is compatible with everything that will be installed; 2 = it is not (the
report names every break); 1 = usage or tool failure. Nothing in the game is written.
"""
import argparse, json, subprocess, sys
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


def installed_plugin_dlls(plugins):
    out = []
    for p in plugins.rglob('*.dll'):
        rel = p.relative_to(plugins)
        if rel.parts[0].lower() == '000shcdese' or 'ARM64' in rel.parts:
            continue
        out.append(p)
    return sorted(out)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--game', required=True)
    ap.add_argument('--candidate-se', required=True)
    ap.add_argument('--bundle')
    ap.add_argument('--json')
    a = ap.parse_args()
    game = Path(a.game).resolve()
    plugins = game / 'BepInEx' / 'plugins'
    candidate = Path(a.candidate_se).resolve()
    if not (candidate / 'SHCDESE.dll').exists():
        raise SystemExit('candidate SE folder has no SHCDESE.dll: ' + str(candidate))

    replaced, extra = {}, []
    if a.bundle:
        bundle = Path(a.bundle).resolve()
        for rec in bundle.glob('*.receipt.json'):
            r = json.loads(rec.read_text(encoding='utf-8'))
            replaced[Path(r['input']['path']).resolve()] = bundle / (rec.name[:-len('.receipt.json')] + '.dll')
        nf = bundle / 'new-files.json'
        if nf.exists():
            extra = [bundle / row['source'] for row in json.loads(nf.read_text(encoding='utf-8')) if row['source'].lower().endswith('.dll')]

    targets = [replaced.get(p.resolve(), p) for p in installed_plugin_dlls(plugins)] + extra
    if not targets:
        print('GATE PASS: no plugin assemblies are installed; nothing can break.')
        sys.exit(0)
    env = [x for d in list(replaced.values()) + extra for x in ('--env', str(d))]
    dirty = run(['git', '-C', str(REPO), 'status', '--porcelain', '--', 'tools/abi']).stdout.strip()
    if dirty:
        raise SystemExit('REFUSED: tools/abi has uncommitted changes; the gate runs only committed tools:\n' + dirty)
    tools_commit = run(['git', '-C', str(REPO), 'log', '-1', '--format=%H', '--', 'tools/abi']).stdout.strip()
    print('gate tools commit ' + tools_commit)
    abicheck = built('AbiCheck')
    report = Path(a.json) if a.json else None
    cmd = ['dotnet', str(abicheck), '--game', str(game), '--se-dir', str(candidate), '--baseline-se-dir', str(plugins / '000shcdese'),
           '--native', '--quiet'] + env + [x for t in targets for x in ('--plugin', str(t))]
    if report:
        cmd += ['--json', str(report)]
    c = run(cmd)
    print(c.stdout.strip())
    failed = c.returncode != 0

    sdk_present = (plugins / 'ByzantineSdk' / 'ByzantineSdk.dll').exists() or any(e.name == 'ByzantineSdk.dll' for e in extra)
    if sdk_present:
        tests = built('AbiTests')
        t = run(['dotnet', str(tests), 'sdk-contracts', '--se-dir', str(candidate), '--game', str(game)])
        print(t.stdout.strip().splitlines()[-1] if t.stdout.strip() else t.stderr.strip())
        failed |= t.returncode != 0
        if t.returncode != 0:
            print('\n'.join(l for l in t.stdout.splitlines() if l.startswith('FAIL')))

    print('GATE ' + ('FAIL: do not install this SE until every plugin above links and every contract holds.' if failed
                     else 'PASS: every installed plugin (with the bundle applied) links against the candidate SE.'))
    sys.exit(2 if failed else 0)


if __name__ == '__main__':
    main()
