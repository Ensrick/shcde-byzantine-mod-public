"""R121 scoped local cape input fitting; unchanged native cloth/loop pipeline."""
import sys
from pathlib import Path
HERE=Path(__file__).resolve().parent;sys.path.insert(0,str(HERE))
import mantle_round_r92 as pipeline
import refit_local_mantle_r121 as local
pipeline.refit=local
if __name__=='__main__':pipeline.main()
