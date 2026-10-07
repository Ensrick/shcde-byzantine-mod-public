"""R123 full-frame saved cased-bow clearance, same R122 contact scope."""
import sys
from pathlib import Path
H=Path(__file__).resolve().parent;sys.path.insert(0,str(H))
import check_bow_case_r122 as check
check.OUT=check.R/'art/border_rider/review/deep_windup_r123'
if __name__=='__main__':check.main()
