"""Reuse the pinned sequential exporter for approved digging only; no game writes."""
import hashlib
from pathlib import Path

H = Path(__file__).resolve().parent
R = H.parents[2]
PROVIDER = R/'art/vanguard/game_ready_r135/resume_pattern_banks.py'
EXPECTED = 'fc28f60e01638dcd953c5673a0d2926c6498aaa1dc161fe0286677fa196aa0d7'

def adapted():
    assert hashlib.sha256(PROVIDER.read_bytes()).hexdigest() == EXPECTED
    text = PROVIDER.read_text(encoding='utf-8')
    edits = [
        ("H=Path(__file__).resolve().parent;R=H.parents[2]",
         "H=Path(__file__).resolve().parents[1]/'game_ready_r135';R=H.parents[2]"),
        ("str(H/'render.py')", "str(R/'art/vanguard/game_ready_r137/render_dig.py')"),
        ("ALL12 GROUPS9 PATTERNS EXPORTED", "APPROVED DIG:15 PHASES8 FACINGS9 PATTERNS EXPORTED")
    ]
    for old, new in edits:
        assert text.count(old) == 1, ('provider contract changed', old)
        text = text.replace(old, new)
    compile(text, str(PROVIDER), 'exec')
    return text

if __name__ == '__main__':
    exec(compile(adapted(), str(PROVIDER), 'exec'), globals())
