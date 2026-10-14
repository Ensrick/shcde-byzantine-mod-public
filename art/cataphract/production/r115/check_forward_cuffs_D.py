"""Unchanged full-action proximity/preservation gate on actual-wrist D."""
from pathlib import Path
H = Path(__file__).resolve().parent
code = (H / 'check_forward_cuffs.py').read_text(encoding='utf8')
for old, new in [("'forward_cuff_receipt.json'", "'forward_cuff_D_receipt.json'"),
                 ("'forward_cuff_checks.json'", "'forward_cuff_D_checks.json'")]:
    assert code.count(old) == 1; code = code.replace(old, new)
exec(compile(code, str(H / 'check_forward_cuffs.py'), 'exec'), {'__file__': str(H / 'check_forward_cuffs.py'), '__name__': '__main__'})
