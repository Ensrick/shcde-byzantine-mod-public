"""R92 media: compose_mantle_r89.py unchanged, pointed at review/mantle_round_r92.

Optional second argument: another review folder (R93 collar_clearance_r93).
"""
import sys
from pathlib import Path
HERE=Path(__file__).resolve().parent;sys.path.insert(0,str(HERE))
import compose_mantle_r89 as compose
compose.OUT=HERE.parents[1]/'review'/(sys.argv[2] if len(sys.argv)>2 else 'mantle_round_r92')

if __name__=='__main__':
    sys.argv=[sys.argv[0],sys.argv[1] if len(sys.argv)>1 else 'riding_loop']
    compose.main()
