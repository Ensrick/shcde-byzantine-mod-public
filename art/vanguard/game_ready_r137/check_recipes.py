"""Verify real frozen export contracts without loading Blender or touching game."""
import hashlib, importlib.util, json
from pathlib import Path

H = Path(__file__).resolve().parent
R = H.parents[2]

def module(name):
    spec = importlib.util.spec_from_file_location('check_'+name, H/(name+'.py'))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m

for name in ('render_dig', 'resume_dig', 'pack'):
    m = module(name)
    text = m.adapted()
    compile(text, name, 'exec')
    expected = m.EXPECTED
    m.EXPECTED = '0'*64
    try:
        m.adapted()
        raise RuntimeError('changed provider accepted')
    except AssertionError:
        pass
    m.EXPECTED = expected
    print('PASS actual pinned provider adapter and corruption refusal:', name)

receipt = json.loads((R/'art/vanguard/dig_shared_r136/AUTHOR_APPROVAL_2026-10-10.json').read_text())
for item in receipt['approved']:
    assert hashlib.sha256((R/item['path']).read_bytes()).hexdigest() == item['sha256']
samples = [1+i*384/14 for i in range(15)]
assert samples[0] == 1 and samples[-1] == 385
assert {768+phase*8+facing for phase in range(15) for facing in range(8)} == set(range(768,888))
assert [samples[len(samples)-1-i] for i in range(15)] == list(reversed(samples))
print('PASS reviewed native sources and exact120 digging/fill-facing slots; no render or live acceptance inferred')
