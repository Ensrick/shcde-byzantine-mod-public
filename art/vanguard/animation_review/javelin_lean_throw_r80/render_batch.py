import bpy,sys,runpy
from pathlib import Path
HERE=Path(__file__).resolve().parent
view=sys.argv[sys.argv.index('--')+1]
for args in ([view],['grip' if view=='throw_side' else 'grip_front','38','50','57']):
 sys.argv=[str(HERE/'check_render.py'),'--']+args
 runpy.run_path(str(HERE/'check_render.py'),run_name='__main__')
