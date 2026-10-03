"""Finish upcoming complete renders in separate folders; publish only after completion.

The sequential package verifier remains authoritative. A competing main finisher
always keeps its folder; these workers never write into its output or packed art.
Both canonical shadow caches are complete before starting this helper.
"""
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor, as_completed
import json, os, subprocess, sys, time

HERE = Path(__file__).resolve().parent
frozen = json.loads((HERE / 'inputs.json').read_text())
blocks = [f'attack_{kind}_{pitch}' for kind in frozen['variants'] for pitch in frozen['pitch_order']]

def finish(pair):
    pattern, beard = pair
    work = HERE / 'out' / pattern / beard
    target = work / 'frames'
    deadline = time.monotonic() + 14400
    while not all((work / 'raw' / b / 'frames.json').exists() for b in blocks):
        if target.exists():
            return f'SKIPPED main finishing {pattern}_{beard}'
        if time.monotonic() > deadline:
            raise TimeoutError(pair)
        time.sleep(5)
    if target.exists():
        return f'SKIPPED main finishing {pattern}_{beard}'
    temporary = work / 'frames_prefinished'
    if temporary.exists():
        raise FileExistsError(temporary)
    with (work / 'prefinish.log').open('w', encoding='utf-8') as log:
        subprocess.run([sys.executable, str(HERE.parent / 'game_ready_r1/finish.py'),
                        '--raw', str(work / 'raw'), '--out', str(temporary),
                        '--groups', *blocks], stdout=log, stderr=subprocess.STDOUT, check=True)
    assert all(len(json.loads((temporary / b / 'frames.json').read_text())['frames']) == 256 for b in blocks)
    try:
        os.rename(temporary, target)  # Windows refuses to replace an existing directory.
    except FileExistsError:
        return f'SKIPPED publication: main owns {pattern}_{beard}; separate output retained'
    return f'PREFINISHED {pattern}_{beard}'

if __name__ == '__main__':
    order=['scalloped_star']+[p for p in frozen['patterns'] if p!='scalloped_star']
    pairs = [(p, b) for p in order for b in frozen['beards']]
    with ThreadPoolExecutor(2) as pool:
        for future in as_completed([pool.submit(finish, p) for p in pairs]):
            print(future.result(), flush=True)
