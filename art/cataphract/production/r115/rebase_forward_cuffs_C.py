"""Separate delta-only right wrist-frame test; preserve failed A/B."""
from pathlib import Path
H = Path(__file__).resolve().parent
code = (H / '_work/forward_cuffs_B/recipe.py').read_text(encoding='utf8')
for old, new in [("'_work/forward_cuffs_B'", "'_work/forward_cuffs_C'"),
                 ("'Cataphract_Forward_Displacement_Cuffs_B.blend'", "'Cataphract_Forward_Displacement_Cuffs_C.blend'"),
                 ("'forward_cuff_B_receipt.json'", "'forward_cuff_C_receipt.json'"),
                 ("rig.pose.bones['lowerarm_' + side].matrix", "rig.pose.bones[('hand_' if side == 'r' else 'lowerarm_') + side].matrix")]:
    assert code.count(old) == (2 if old.startswith('rig.') else 1), old
    code = code.replace(old, new)
(H / '_work/forward_cuffs_C').mkdir(parents=True, exist_ok=True)
(H / '_work/forward_cuffs_C/recipe.py').write_text(code, encoding='utf8')
exec(compile(code, str(H / 'rebase_forward_cuffs.py'), 'exec'), {'__file__': str(H / 'rebase_forward_cuffs.py'), '__name__': '__main__'})
