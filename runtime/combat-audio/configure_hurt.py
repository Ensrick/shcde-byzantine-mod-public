"""Config-only hurt correction: committed inputs, lock, currency, probe, ABI, rollback.

Plans are read-only. Applies never start/close the game, rebuild its plugins,
replace sound banks or rewrite historical installation receipts.
"""
import argparse
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import uuid

ROOT = Path(__file__).resolve().parents[2]
OWNED = ['runtime/combat-audio/configure_hurt.py', 'runtime/combat-audio/set_hurt_chance.ps1',
         'runtime/combat-audio/hurt-checks/Program.cs', 'runtime/combat-audio/hurt-checks/HurtChecks.csproj']
CONFIG = 'BepInEx/config/ByzantineCombatAudio.cfg'
PLUGIN = 'BepInEx/plugins/ByzantineCombatAudio/ByzantineCombatAudio.dll'
SE = 'BepInEx/plugins/000shcdese/SHCDESE.dll'
NATIVE = 'Stronghold Crusader Definitive Edition_Data/Plugins/x86_64/CrusaderDE.dll'
PATTERN = re.compile(rb'(?m)^NonfatalMeleeHurtPercent[ \t]*=[ \t]*(\d+)[ \t]*\r?$')

def sha(data): return hashlib.sha256(data).hexdigest()
def stamp(): return datetime.now(timezone.utc).isoformat()
def write_json(path, data): path.write_bytes((json.dumps(data, indent=2)+'\n').encode())
def change(config, percent):
    if not 0 <= percent <= 100: raise ValueError('Percent outside 0..100')
    matches = list(PATTERN.finditer(config))
    if len(matches) != 1: raise ValueError('Expected exactly one hurt chance setting')
    m = matches[0]
    sections = re.findall(rb'(?m)^\[([^\]\r\n]+)\][ \t]*\r?$', config[:m.start()].removeprefix(b'\xef\xbb\xbf'))
    if not sections or sections[-1] != b'Audio': raise ValueError('Hurt chance must belong to [Audio]')
    previous = int(m.group(1))
    if not 0 <= previous <= 100: raise ValueError('Invalid existing hurt chance')
    return config[:m.start(1)]+str(percent).encode()+config[m.end(1):], previous

def protected(game):
    result = {}
    for relative in ['BepInEx/plugins', 'BepInEx/core', 'BepInEx/patchers', 'BepInEx/config']:
        folder = game/relative
        if folder.exists():
            for p in folder.rglob('*'):
                if p.is_file() and p.relative_to(game).as_posix() != CONFIG:
                    result[p.relative_to(game).as_posix()] = sha(p.read_bytes())
    result[NATIVE] = sha((game/NATIVE).read_bytes())
    return result

def atomic_config(target, data):
    temp = target.with_name(target.name+'.hurt-'+uuid.uuid4().hex+'.tmp')
    try:
        with temp.open('xb') as stream:
            stream.write(data); stream.flush(); os.fsync(stream.fileno())
        os.replace(temp, target)
    finally:
        if temp.exists(): temp.unlink()

class Gates:
    """Production boundaries. Test doubles are confined to offline fixtures."""
    def run(self, args, output=None, allow_failure=False):
        r = subprocess.run(args, cwd=ROOT, capture_output=True, text=True, encoding='utf-8')
        if output: output.write_bytes((r.stdout+r.stderr).encode())
        if r.returncode and not allow_failure: raise RuntimeError('Gate failed: '+args[0]+' '+r.stdout[-1000:]+r.stderr[-1000:])
        return r
    def closed(self):
        r = self.run(['pwsh', '-NoProfile', '-Command', "if(Get-Process -Name 'Stronghold Crusader Definitive Edition' -ErrorAction SilentlyContinue){exit 3}"], allow_failure=True)
        if r.returncode: raise RuntimeError('Game running; no config write')
    def currency(self, game, directory):
        output = directory/'dependency-currency.json'
        self.run(['pwsh', '-NoProfile', '-File', str(ROOT/'tools/dependencies/check_script_extender.ps1'), '-GamePath', str(game), '-OutputPath', str(output)], directory/'dependency-check.txt', True)
        data = json.loads(output.read_text(encoding='utf-8-sig'))
        if data.get('passed') is not True: raise RuntimeError('Dependency promotion blocked: '+data.get('reason', 'unknown'))
        return data
    def abi(self, game, directory, label):
        r = self.run(['dotnet', str(ROOT/'tools/abi/AbiCheck/bin/Release/net9.0/AbiCheck.dll'), '--game', str(game), '--native'], directory/(label+'-abi.txt'))
        lines = [x for x in r.stdout.splitlines() if x.startswith('PASS:')]
        if len(lines) != 1: raise RuntimeError('No unambiguous AbiCheck PASS')
        return lines[0]
    def source(self, commit, directory):
        commit = self.run(['git', 'rev-parse', commit]).stdout.strip()
        for relative in OWNED:
            data = subprocess.check_output(['git', 'show', commit+':'+relative], cwd=ROOT)
            if (ROOT/relative).read_bytes().replace(b'\r\n', b'\n') != data.replace(b'\r\n', b'\n'):
                raise RuntimeError('Owned source differs from committed inputs: '+relative)
            target = directory/'source'/relative
            target.parent.mkdir(parents=True, exist_ok=True); target.write_bytes(data)
        return commit
    def probe(self, game, directory):
        project = directory/'source/runtime/combat-audio/hurt-checks/HurtChecks.csproj'
        self.run(['dotnet', 'build', str(project), '-c', 'Release', '-nologo'], directory/'probe-build.txt')
        exe = project.parent/'bin/Release/net481/HurtChecks.exe'
        self.run([str(exe), str(game), str(directory/'installed-hurt-probe.txt')], directory/'probe-run.txt')
        return sha(exe.read_bytes())

def plan(game, directory, percent, commit, gates):
    directory = directory.resolve(); game = game.resolve()
    if directory == game or game in directory.parents: raise ValueError('Plan must stay outside game')
    directory.mkdir(parents=True, exist_ok=False)
    config = (game/CONFIG).read_bytes(); candidate, previous = change(config, percent)
    (directory/'before.cfg').write_bytes(config); (directory/'candidate.cfg').write_bytes(candidate)
    for name in ['LogOutput.log', 'byzantine-install-journal.jsonl']:
        p = game/'BepInEx'/name
        if p.exists(): (directory/name).write_bytes(p.read_bytes())
    (directory/'ByzantineCombatAudio.dll').write_bytes((game/PLUGIN).read_bytes())
    data = {'schema':'byzantine_hurt_config_plan/1', 'at_utc':stamp(), 'state':'PROPOSED', 'percent':percent,
            'previous_percent':previous, 'source_commit':commit, 'config_before_sha256':sha(config),
            'config_candidate_sha256':sha(candidate), 'plugin_sha256':sha((game/PLUGIN).read_bytes()),
            'se_sha256':sha((game/SE).read_bytes()), 'protected':protected(game), 'promotion_blocks':[],
            'activation':'next author launch; melee and existing projectile filters share this setting',
            'acceptance':'AUD-01/#34 stays OPEN pending author in-game acceptance; AUD-02 is separate'}
    for name, action in [('source', lambda:gates.source(commit, directory)), ('dependency', lambda:gates.currency(game, directory)), ('abi', lambda:gates.abi(game, directory, 'plan'))]:
        try: data[name+'_result'] = action()
        except Exception as ex: data['promotion_blocks'].append(name+': '+str(ex))
    if 'source_result' in data:
        data['source_commit'] = data['source_result']
        try: data['probe_sha256'] = gates.probe(game, directory)
        except Exception as ex: data['promotion_blocks'].append('probe: '+str(ex))
    if data['promotion_blocks']: data['state'] = 'PROPOSED_BLOCKED'
    write_json(directory/'plan.json', data)
    return data

def apply(game, directory, session, gates):
    game = game.resolve(); directory = directory.resolve()
    if directory == game or game in directory.parents: raise ValueError('Plan must stay outside game')
    data = json.loads((directory/'plan.json').read_text())
    if data.get('schema') != 'byzantine_hurt_config_plan/1' or data.get('promotion_blocks'):
        raise RuntimeError('Plan not promotable; resolve gates and create a fresh plan')
    candidate = (directory/'candidate.cfg').read_bytes()
    if sha(candidate) != data['config_candidate_sha256']: raise RuntimeError('Candidate changed')
    expected, previous = change((directory/'before.cfg').read_bytes(), data['percent'])
    if expected != candidate or previous != data['previous_percent']: raise RuntimeError('Candidate exceeds exact chance edit')
    gates.closed()
    sys.path.insert(0, str(ROOT/'tools/game_install')); import install_lock
    token = install_lock.acquire(game, session, 'AUD-01 config-only hurt restoration', 30, False)
    if not token: raise RuntimeError('Other installer owns game; no config write')
    changed = False; before = None; receipt = directory/'install.json'
    try:
        gates.closed(); gates.source(data['source_commit'], directory)
        currency = gates.currency(game, directory)
        if sha((game/SE).read_bytes()) != data['se_sha256']: raise RuntimeError('SE changed; replan on installed stack')
        before = (game/CONFIG).read_bytes()
        if sha(before) != data['config_before_sha256'] or protected(game) != data['protected']: raise RuntimeError('Installed inputs changed; replan')
        gates.probe(game, directory); gates.abi(game, directory, 'before'); gates.closed()
        if (game/CONFIG).read_bytes() != before or protected(game) != data['protected']: raise RuntimeError('Concurrent input change; replan')
        atomic_config(game/CONFIG, candidate); changed = True
        if (game/CONFIG).read_bytes() != candidate or protected(game) != data['protected']: raise RuntimeError('Post-write mismatch')
        abi = gates.abi(game, directory, 'after')
        result = {'schema':'byzantine_hurt_config_install/1', 'at_utc':stamp(), 'source_commit':data['source_commit'],
                  'state':'INSTALLED; activation/listening pending author launch', 'previous_percent':previous, 'percent':data['percent'],
                  'config_relative_path':CONFIG, 'config_sha256':sha(candidate), 'plugin_sha256':data['plugin_sha256'],
                  'se_version':currency['installedVersion'], 'se_sha256':data['se_sha256'], 'abicheck':abi,
                  'rollback':'before.cfg beside this receipt; historical installed.json unchanged', 'protected_unchanged':True,
                  'coverage':'Actual installed melee/native clone probe; no game startup or audible acceptance. DLLs/banks unchanged.'}
        write_json(receipt, result)
        install_lock.journal(game, {'session':session, 'action':'change', 'summary':f'AUD-01 hurt chance {previous}% -> {data["percent"]}%; config only; activation/listening pending', 'receipt':str(receipt), 'abicheck':abi})
        return result
    except Exception:
        if changed:
            if (game/CONFIG).read_bytes() != candidate: raise RuntimeError('Config changed during rollback; preserve backup and inspect')
            atomic_config(game/CONFIG, before)
            abi = gates.abi(game, directory, 'rollback')
            install_lock.journal(game, {'session':session, 'action':'change', 'summary':'AUD-01 chance edit rolled back; original config restored', 'receipt':str(receipt), 'abicheck':abi})
        raise
    finally: install_lock.release(game, token)

def main():
    ap = argparse.ArgumentParser(description=__doc__); ap.add_argument('--game', required=True, type=Path)
    mode = ap.add_mutually_exclusive_group(required=True); mode.add_argument('--plan', type=Path); mode.add_argument('--apply', type=Path)
    ap.add_argument('--percent', type=int, default=10); ap.add_argument('--source-commit', default='HEAD'); ap.add_argument('--session', default='Sol Hoplite audio AUD-01')
    a = ap.parse_args(); gates = Gates()
    result = plan(a.game, a.plan, a.percent, a.source_commit, gates) if a.plan else apply(a.game, a.apply, a.session, gates)
    print(json.dumps({k:v for k,v in result.items() if k != 'protected'}, indent=2))
if __name__ == '__main__': main()
