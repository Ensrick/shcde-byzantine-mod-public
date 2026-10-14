"""Same-camera original versus actual-wrist D, earlier files retained."""
from pathlib import Path
H = Path(__file__).resolve().parent
code = (H / 'render_cuff_comparison.py').read_text(encoding='utf8')
for old, new in [("'_work/forward_cuffs/comparison'", "'_work/forward_cuffs_D/comparison'"),
                 ("'forward_cuff_receipt.json'", "'forward_cuff_D_receipt.json'"),
                 ("'forward_cuff_comparison.json'", "'forward_cuff_D_comparison.json'")]:
    assert code.count(old) == 1; code = code.replace(old, new)
exec(compile(code, str(H / 'render_cuff_comparison.py'), 'exec'), {'__file__': str(H / 'render_cuff_comparison.py'), '__name__': '__main__'})
