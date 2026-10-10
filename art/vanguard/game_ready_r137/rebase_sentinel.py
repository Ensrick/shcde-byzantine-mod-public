"""Offline exact single-method rebase onto the newly installed Sentinel R80.

Do not rebuild shared dirty sources. Preserve the prior reviewed Vanguard
candidate, carry the actual installed Sentinel selector over, and execute both
owners' compiled production checks. This does not install or approve graphics.
"""
import argparse
import hashlib
import io
import json
import shutil
import subprocess
import tarfile
from pathlib import Path

H = Path(__file__).resolve().parent; R = H.parents[2]
sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()
read = lambda p: json.loads(Path(p).read_text(encoding='utf-8-sig'))
SENTINEL = '958b21f1e8ea7f3c1312c85cd606ba5ebe8810c5'
LIVE = '5d23026e091a14bd752e1d127843eac49fadb4245a24ddf4fc67c2af657d0473'
PRIOR = '6e80b9c7b623d1861ea2c465f009c0b1b2f7f0e894c50a2330e70f1b02be2d68'
QUIET = '7791e0e35ba4a25902a0de5bdc998aaa9943474453bb53eef2848e6458edf734'


def run(args, log, red=False):
    p = subprocess.run(list(map(str, args)), cwd=R, capture_output=True,
                       text=True, encoding='utf-8', errors='replace')
    log.write_text(p.stdout+p.stderr, encoding='utf-8')
    assert (p.returncode != 0 if red else p.returncode == 0), (str(log), p.stdout[-1000:], p.stderr[-1000:])


def export(ref, paths, out):
    raw = subprocess.check_output(['git', 'archive', '--format=tar', ref, '--', *paths], cwd=R)
    with tarfile.open(fileobj=io.BytesIO(raw)) as t:
        assert all((out/m.name).resolve().is_relative_to(out.resolve()) for m in t.getmembers())
        t.extractall(out, filter='data')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--commit', required=True); ap.add_argument('--prior', type=Path, required=True)
    ap.add_argument('--out', type=Path, required=True); a = ap.parse_args()
    game = Path('C:/Program Files (x86)/Steam/steamapps/common/Stronghold Crusader Definitive Edition')
    live = game/'BepInEx/plugins/ByzantineUnits/ByzantineUnits.dll'
    assert sha(live) == LIVE, 'Actual shared baseline advanced again: stop/reconcile'
    prior = a.prior.resolve(); assert sha(prior/'ByzantineUnits.dll') == PRIOR
    assert read(prior/'build.json')['sourceCommit'].startswith('940052eb19')
    commit = subprocess.check_output(['git', 'rev-parse', a.commit], cwd=R, text=True).strip()
    relative = H.relative_to(R).as_posix()
    frozen = subprocess.check_output(['git', 'show', commit+':'+relative+'/rebase_sentinel.py'], cwd=R)
    assert frozen.replace(b'\r\n', b'\n') == Path(__file__).read_bytes().replace(b'\r\n', b'\n')
    receipt = read(R/'art/sentinel/game_ready_r80/install_receipt.json')
    assert receipt['source_commit'] == SENTINEL
    row = next(x for x in receipt['files'] if x['target'].endswith('/ByzantineUnits.dll'))
    assert row['before'] == QUIET and row['sha256'] == LIVE
    backups = list(Path(receipt['backup']).rglob('ByzantineUnits.dll'))
    assert len(backups) == 1 and sha(backups[0]) == QUIET
    out = a.out.resolve(); out.mkdir(exist_ok=False, parents=True)
    shutil.copy2(live, out/'actual_live.dll'); shutil.copy2(backups[0], out/'quiet_baseline.dll')
    export(commit, [relative], out/'own_source')
    export(SENTINEL, ['art/sentinel/game_ready_r80'], out/'sentinel_source')
    own = out/'sentinel_source/art/sentinel/game_ready_r80'
    run(['dotnet', 'build', own/'Helper.csproj', '-c', 'Release', '-nologo', '-v', 'q',
         '-p:BaselineDLL='+str(out/'quiet_baseline.dll'), '-o', out/'Helper'], out/'helper_build.log')
    run(['dotnet', 'build', own/'Tool.csproj', '-c', 'Release', '-nologo', '-v', 'q',
         '-o', out/'OriginalTool'], out/'original_tool_build.log')
    tool = out/'OriginalTool/SentinelR80Tool.dll'; helper = out/'Helper/SentinelR80Helper.dll'
    # Establish exactly the new installed change against its committed source.
    run(['dotnet', tool, 'scope', game, out/'quiet_baseline.dll', out/'actual_live.dll',
         out/'installed_sentinel_scope.json', helper], out/'installed_sentinel_scope.log')
    adapted = own/'Tool.cs'; text = adapted.read_text()
    for old, new in (
        ('=="0.1.60.2","Installed baseline advanced"', '=="0.1.66","Vanguard prior candidate advanced"'),
        ('new CustomAttributeArgument(b.TypeSystem.String,"0.1.60.3")', 'new CustomAttributeArgument(b.TypeSystem.String,"0.1.66")'),
        ('=="0.1.60.3","Wrong plugin version"', '=="0.1.66","Wrong plugin version"')):
        assert text.count(old) == 1, ('Changed committed Sentinel tool contract', old)
        text = text.replace(old, new)
    adapted.write_text(text)
    run(['dotnet', 'build', own/'Tool.csproj', '-c', 'Release', '-nologo', '-v', 'q',
         '-o', out/'AdaptedTool'], out/'adapted_tool_build.log')
    tool = out/'AdaptedTool/SentinelR80Tool.dll'; candidate = out/'ByzantineUnits.dll'
    run(['dotnet', tool, 'patch', game, prior/'ByzantineUnits.dll', out/'actual_live.dll', candidate], out/'patch.log')
    run(['dotnet', tool, 'scope', game, prior/'ByzantineUnits.dll', candidate,
         out/'single_method_scope.json', out/'actual_live.dll'], out/'single_method_scope.log')
    run(['dotnet', tool, 'corruption', game, prior/'ByzantineUnits.dll', candidate,
         out/'negative_controls', out/'actual_live.dll'], out/'negative_controls.log')
    for mode in ('sequence', 'pipeline'):
        run(['dotnet', tool, mode, game, candidate, out/(mode+'.json')], out/(mode+'.log'))
    run(['dotnet', tool, 'melee', game, out/'actual_live.dll', candidate, out/'melee_preserved.json'], out/'melee_preserved.log')
    checker = prior/'scope_checker/bin/Release/net9.0/CompiledScope.dll'
    assert checker.is_file()
    run(['dotnet', checker, out/'actual_live.dll', candidate, out/'compiled_scope.json'], out/'compiled_scope.log')
    assert read(out/'compiled_scope.json')['unexpectedDifferences'] == []
    bow = read(R/'runtime/combat-audio/BOW_SOUND_INSTALL_2026-10-09.json')
    for rel, entry in bow['files'].items(): assert sha(game/rel) == entry['after']
    assert sha(live) == LIVE, 'Live Units advanced during offline rebase'
    info = Path(read(prior/'build.json')['info']); shutil.copy2(info, out/'info.json')
    record = {'schema': 'vanguard_r137_sentinel_rebase/1', 'sourceCommit': commit,
              'priorVanguardSource': read(prior/'build.json')['sourceCommit'], 'sentinelSource': SENTINEL,
              'baselineDLLSHA256': LIVE, 'priorCandidateSHA256': PRIOR, 'candidateSHA256': sha(candidate),
              'version': '0.1.66', 'installed': False, 'promotionReady': False,
              'scope': 'Carry exact installed Sentinel ArtSlot over prior compiled Vanguard candidate. All other prior candidate methods/layouts preserved; current live non-owned methods checked. No game writes.',
              'remaining': 'Complete full Vanguard graphics, fresh candidate/whole ABI and guarded installation.'}
    (out/'rebase.json').write_text(json.dumps(record, indent=2)+'\n')
    print('PASS actual installed Sentinel scope, single-method preservation, corruption refusals, compiled sequences/composition/melee and current foreign methods:', sha(candidate))


if __name__ == '__main__': main()
