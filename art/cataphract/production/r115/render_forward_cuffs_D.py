"""Same complete three-view native review on source-specific D."""
from pathlib import Path
H = Path(__file__).resolve().parent
code = (H / 'render_forward_cuffs.py').read_text(encoding='utf8')
for old, new in [("'_work/forward_cuffs/review'", "'_work/forward_cuffs_D/review'"),
                 ("'forward_cuff_receipt.json'", "'forward_cuff_D_receipt.json'"),
                 ("'forward_cuff_checks.json'", "'forward_cuff_D_checks.json'"),
                 ("'forward_cuff_render.json'", "'forward_cuff_D_render.json'")]:
    assert code.count(old) == 1; code = code.replace(old, new)
exec(compile(code, str(H / 'render_forward_cuffs.py'), 'exec'), {'__file__': str(H / 'render_forward_cuffs.py'), '__name__': '__main__'})
