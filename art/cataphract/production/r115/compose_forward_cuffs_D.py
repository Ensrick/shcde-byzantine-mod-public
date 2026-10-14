"""Same decoded complete review format for separate D; old media retained."""
from pathlib import Path
H = Path(__file__).resolve().parent
code = (H / 'compose_forward_cuffs.py').read_text(encoding='utf8')
for old, new in [("'forward_cuff_render.json'", "'forward_cuff_D_render.json'"),
                 ("'forward_cuff_media.json'", "'forward_cuff_D_media.json'"),
                 ('forward_cuffs_{', 'forward_cuffs_D_{')]:
    assert code.count(old) == (4 if old.startswith('forward_cuffs_') else 2 if old == "'forward_cuff_media.json'" else 1), old
    code = code.replace(old, new)
exec(compile(code, str(H / 'compose_forward_cuffs.py'), 'exec'), {'__file__': str(H / 'compose_forward_cuffs.py'), '__name__': '__main__'})
