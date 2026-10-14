"""Same complete-action native checks on C, no weakened gate."""
from pathlib import Path
H = Path(__file__).resolve().parent
code = (H / 'check_forward_cuffs.py').read_text(encoding='utf8')
for old, new in [("'forward_cuff_receipt.json'", "'forward_cuff_C_receipt.json'"),
                 ("'forward_cuff_checks.json'", "'forward_cuff_C_checks.json'")]:
    assert code.count(old) == 1; code = code.replace(old, new)
exec(compile(code, str(H / 'check_forward_cuffs.py'), 'exec'), {'__file__': str(H / 'check_forward_cuffs.py'), '__name__': '__main__'})
