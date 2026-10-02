import sys
from pathlib import Path
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'hoplite_body_candidate'))
import review as r,common as c
r.HERE=HERE;r.SOURCE=c.CANDIDATE;r.CANDIDATE=HERE/'Sentinel_Carry_R1.blend'
if sys.argv[-1]=='after':
    r.unit.ACTIONS['walk']=('Sentinel_Walk_Carry_R1',None,None)
    r.unit.ACTIONS['run']=('Sentinel_Run_Carry_R1',None,None)
if __name__=='__main__':r.main()
