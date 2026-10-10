"""Pack retained R135 appearance frames plus approved native digging frames.

The additional triangular shape is deliberately a separate required gate: this
packer cannot mark an18-bank runtime ready using only nine original-shape banks.
"""
import hashlib
from pathlib import Path

H = Path(__file__).resolve().parent
R = H.parents[2]
PROVIDER = R/'art/vanguard/game_ready_r135/pack.py'
EXPECTED = '245aa4c7644b708d7807952e83d212aebda92af3f18c0025881bc678b81e9003'

def adapted():
    assert hashlib.sha256(PROVIDER.read_bytes()).hexdigest() == EXPECTED
    text = PROVIDER.read_text(encoding='utf-8')
    edits = [
        ("base=O/'baseline/Vanguard/body_skirmisher'", "base=Path(plan['retained_r135_output'])/'baseline/Vanguard/body_skirmisher'"),
        ("d=O/'frames'/key/group['name'];record=read(d/'frames.json')",
         "d=Path(plan['dig_output'] if group['name']=='dig' else plan['retained_r135_output'])/'frames'/key/group['name'];record=read(d/'frames.json');assert record['source']==group"),
        ("assert all(int(r['slot'])<768 or int(r['slot'])>887 for r in updated),'blocked digging changed'",
         "assert {int(r['slot']) for r in updated if 768<=int(r['slot'])<=887}==set(range(768,888)),'approved digging coverage incomplete'"),
        ("d=O/'frames'/key/'alert_javelin'", "d=Path(plan['retained_r135_output'])/'frames'/key/'alert_javelin'")
    ]
    for old, new in edits:
        assert text.count(old) == 1, ('provider contract changed', old)
        text = text.replace(old, new)
    compile(text, str(PROVIDER), 'exec')
    return text

if __name__ == '__main__':
    exec(compile(adapted(), str(PROVIDER), 'exec'), globals())
