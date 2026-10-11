import os,runpy
from pathlib import Path
os.environ['R153_REV']='D'
os.environ['R153_FULL']='0';runpy.run_path(str(Path(__file__).with_name('render_review.py')),run_name='__main__')
os.environ['R153_FULL']='1';runpy.run_path(str(Path(__file__).with_name('render_review.py')),run_name='__main__')
