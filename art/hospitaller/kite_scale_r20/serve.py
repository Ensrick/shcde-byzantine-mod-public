"""Reuse the R18 renderer with the author's last Templar look as UI default."""
from pathlib import Path
import runpy
import sys

here = Path(__file__).resolve().parent
sys.path.insert(0, str(here.parent / 'shield_pennant_r18'))
import common

common.DEFAULT = dict(common.DEFAULT, cross='templar', pattern='team_on_white')
runpy.run_path(str(common.HERE / 'server.py'), run_name='__main__')
