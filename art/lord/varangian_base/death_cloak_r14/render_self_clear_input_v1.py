"""One unsimulated starting-cloth view; expressly not full death review."""
import bpy
from pathlib import Path
for ob in bpy.context.scene.objects:
    for modifier in ob.modifiers:
        if modifier.type=='CLOTH':modifier.show_viewport=modifier.show_render=False
cloth=bpy.data.objects['Lord_R14_Unified_Native_Cloth']
shell=cloth.modifiers.new('Actual2mm starting-cloth shell','SOLIDIFY');shell.thickness=.002;shell.offset=0
base=Path(__file__).with_name('render_action.py');code=base.read_text()
old="report=json.loads((source.parent/'report.json').read_text());sc=bpy.context.scene"
assert code.count(old)==1
code=code.replace(old,"report=dict(candidate_sha256=hashlib.sha256(source.read_bytes()).hexdigest(),review_frames=[120,444],fps=60);sc=bpy.context.scene")
code=code.replace('for f in range(start,end+1):','for f in [start]:').replace('(240,320)','(480,640)').replace('resolution=[240,320]','resolution=[480,640]')
code=code.replace("frames=[start,end]","frames=[start]").replace('Complete death, actual atlas Cycles/material/light/tint path; reduced review resolution; no sprites, geometry changes or scene save','One unsimulated initial-cloth pose only, actual atlas material/light/tint path. Not completed physics, action review or acceptance; no source save or install.')
exec(compile(code,str(base),'exec'),globals())
