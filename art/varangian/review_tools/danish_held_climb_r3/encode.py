"""Use the established 145-frame, 30 fps climb video encoder."""
from pathlib import Path
import runpy
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import common

common.M = common.MEDIA
common.S = common.WORK
common.record = common.write
runpy.run_path(str(common.TOOLS.parent / 'axe_ladder_climb_r2/encode.py'), run_name='__main__')
