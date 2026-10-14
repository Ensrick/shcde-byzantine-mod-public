"""Preserve A and test complete-turn lateral clearance, not frame-wise dodges."""
import ast
from pathlib import Path
O=Path(__file__).resolve().parent
text=(O/'probe.py').read_text()
def swap(a,b,count=1):
    global text
    assert text.count(a)==count,(a,text.count(a));text=text.replace(a,b)
swap('def trajectory(amount):','def trajectory(amount,lateral):')
swap('upper+=np.array([0,(amount-.15)*weight,0])','upper+=np.array([lateral*weight,(amount-.15)*weight,0])')
swap("'BR_R89_Display_Male_Peasant_Arms')","'BR_R89_Display_Male_Peasant_Arms','BR_R89_Display_BR_Bow')")
swap("failed=sorted({h['frame'] for h in old['hard_lance_body_horse_hits']})","failed=sorted({h['frame'] for h in old['hard_lance_body_horse_hits']}|{p['frame'] for p in json.loads((O/'saved_audit_A.json').read_bytes())['contacts']['R159_Carried_Lance'] for h in p['hits'] if h['name']=='BR_R89_Display_BR_Bow'})")
swap('for amount in (.15,.20,.24,.28,.34):','for amount,lateral in ((.15,0),(.34,0),(.24,-.10),(.24,.10),(.34,-.10),(.34,.10),(.34,-.20),(.34,.20),(.44,-.10),(.44,.10)):')
swap('path=trajectory(amount);hits=[]','path=trajectory(amount,lateral);hits=[]')
swap("{'rearward_slide_m':amount,'hard_hits':hits}","{'rearward_slide_m':amount,'lateral_slide_m':lateral,'hard_hits':hits}")
swap("'## R159 CONTROL',amount,'hits'","'## R159 B CONTROL',amount,lateral,'hits'")
swap("O/'probe.json'","O/'probe_B.json'")
swap("O/'selection.json'","O/'selection_B.json'")
swap("{'amount':passing['rearward_slide_m'],'scope'","{'amount':passing['rearward_slide_m'],'lateral':passing['lateral_slide_m'],'scope'")
swap("'## R159 SELECTED',passing['rearward_slide_m']","'## R159 B SELECTED',passing['rearward_slide_m'],passing['lateral_slide_m']")
swap('including all25 previous quarter failures','including all prior rider and bow crossing quarters')
ast.parse(text);dest=O/'probe_B.py';assert not dest.exists();dest.write_text(text)
print('Prepared B probe: includes actual bow, inherited body guard and all known failing quarters.')
