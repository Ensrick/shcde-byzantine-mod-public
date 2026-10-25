"""Bind the unchanged B inspection/render tools to isolated final C outputs."""
import sys,runpy
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
import common
def execute(stage,variant='c'):
    original_read=Path.read_text
    mapping={n+'_b.json':n+'_'+variant+'.json' for n in ['manifest','native_checks','render_receipt','media_inputs','video_receipt','proof_receipt','asset_articulation_checks']}
    def read(p,*args,**kwargs):
        if p.parent==common.S and p.name in mapping:return original_read(p.with_name(mapping[p.name]),*args,**kwargs)
        return original_read(p,*args,**kwargs)
    Path.read_text=read
    original_record=common.record
    def record(name,value):original_record(mapping.get(name,name),value)
    common.record=record;common.M=common.M/('current_'+variant)
    runpy.run_path(str(common.H/(stage+'.py')),run_name='__main__')
