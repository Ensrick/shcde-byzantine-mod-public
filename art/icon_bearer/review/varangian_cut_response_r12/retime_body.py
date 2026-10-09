"""More cloth response during delivery; preserve the exact accepted pose path."""
import hashlib, sys
from pathlib import Path
sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[4]
prior = ROOT/'art/icon_bearer/review/varangian_cut_settle_r7'
sys.path.insert(0, str(prior))
src = prior/'retime_body.py'
assert hashlib.sha256(src.read_bytes()).hexdigest() == '4d7311b9dfacee529025dd007dfb89e5eefa785593fdf94c248ff33847abf47b'
code = src.read_text()
def swap(old, new):
    global code
    assert code.count(old) == 1, old
    code = code.replace(old, new)
swap("choices=('7','9','10'),default='7'", "choices=('12',),default='12'")
swap("default=3);ap.add_argument('--first',type=int,default=145)", "default=3);ap.add_argument('--first',type=int,default=205)")
swap("'D:/CodexArtReviews/icon_bearer_varangian_cut_settle_r'+args.revision", "'D:/CodexArtReviews/icon_bearer_varangian_cut_response_r'+args.revision")
code = code.replace("args.revision=='10'", "args.revision=='12'")
swap('assert FACTOR==9', 'assert FACTOR==3')
swap("[[1,1],[84,84],[85,FIRST],[115,FIRST+270],[121.75,FIRST+594],[130,FIRST+627],[190,FIRST+867]]", "[[1,1],[84,84],[85,FIRST],[107,FIRST+66],[115,FIRST+138],[121.75,FIRST+462],[130,FIRST+495],[190,FIRST+735]]")
swap('(84,85,115,121.75,130,190)', '(84,85,107,115,121.75,130,190)')
code = code.replace('IB_Cut_Settle_R', 'IB_Cut_Response_R')
swap('late_recovery_factor=48,held_diagnostic_factor=4', 'delivery_factor=3,early_recovery_factor=9,late_recovery_factor=48,held_diagnostic_factor=4')
exec(compile(code,str(__file__),'exec'),globals())
