"""Actual active-action review; never display an extra rest tail as the fix."""
import hashlib
import sys
from pathlib import Path
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
from clock import map_frame,source_phases
ROOT=Path(__file__).resolve().parents[4]
src=ROOT/'art/icon_bearer/review/victory_r8/render_victory.py'
assert hashlib.sha256(src.read_bytes()).hexdigest()=='95de9f0844afd2db5cf85c5ac9994b5d4fa38cb8eeb5b6e383a7548b522a4700'
code=src.read_text()
def replace(old,new):
    global code
    assert code.count(old)==1,old
    code=code.replace(old,new)
replace('sc.cycles.samples=12','sc.cycles.samples=8')
replace('Cycles OptiX12 samples','Cycles OptiX8 samples')
replace('if not a.body_only:last+=a.settle',"body=json.loads((folder/'body_receipt.json').read_text());clock=body['retiming']\nlast=round(clock.get('active_end',round(clock['first']+clock['factor']*(61.666666666666664-25))))\nassert a.settle==0, 'Do not hide missing cloth recovery in a preview-only tail'")
replace("if frames[-1]!=last:frames.append(last)","if frames[-1]!=last:frames.append(last)\nsource_frames=source_phases(clock,a.probe) if 'knots' in clock else [clock['source_first']+(f-first)/clock['factor'] for f in frames]\nif 'knots' in clock:frames=[map_frame(f,clock) for f in source_frames]\nassert frames[-1]==last")
replace('sc.frame_set(f);bpy.context.view_layer.update()','sc.frame_set(math.floor(f),subframe=f%1);bpy.context.view_layer.update()')
replace("'fps':30,'step':a.step,","'fps':30,'step':a.step,'clock':clock,'source_frames':source_frames,'intended_playback_factor':clock['factor'],'active_end':last,'preview_tail_frames':0,")
exec(compile(code,str(__file__),'exec'),globals())
