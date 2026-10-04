import bpy,sys,runpy,json
from pathlib import Path
HERE=Path(__file__).resolve().parent
view=sys.argv[sys.argv.index('--')+1]
grip='grip' if view=='throw_side' else 'grip_front'
for args in ([grip,'18','30','40'],[view]):
 sys.argv=[str(HERE/'check_render.py'),'--']+args
 runpy.run_path(str(HERE/'check_render.py'),run_name='__main__')
m=json.loads((HERE/'manifest.json').read_text())
bpy.ops.wm.open_mainfile(filepath=m['source_scene'])
sys.argv=[str(HERE/'check_render.py'),'--',grip+'_before','18']
runpy.run_path(str(HERE/'check_render.py'),run_name='__main__')
