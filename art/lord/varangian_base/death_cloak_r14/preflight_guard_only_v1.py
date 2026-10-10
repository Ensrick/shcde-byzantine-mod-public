"""Read-only retained thicker-helmet geometry versus all nominal attachments."""
import bpy,bmesh
from pathlib import Path
base=Path(__file__).with_name('preflight_head_helmet_margin_v2.py')
proxy=bpy.data.objects['R14 thin helmet guard'];helmet=bpy.data.objects['Lord_Helmet_Cylinder.001']
assert proxy.hide_render and proxy.parent==helmet.parent and proxy.parent_bone==helmet.parent_bone=='Head'
bm=bmesh.new();bm.from_mesh(proxy.data);bm.transform(proxy.matrix_world)
assert all(len(e.link_faces)==2 for e in bm.edges) and bm.calc_volume(signed=True)>0
volume=bm.calc_volume(signed=True);bm.free()
code=base.read_text()
edits=[("names=['CC0_Head_Only','Lord_Helmet_Cylinder.001']","names=['R14 thin helmet guard']"),
 ('.0065','.0055'),('proposed_outer_m=.003','proposed_outer_m=.002'),
 ('head_helmet_margin_3mm_preflight.json','guard_only_margin_preflight.json'),
 ('Head/helmet6.5mm','Thicker-helmet5.5mm'),('Head/helmet margin PASS','Thicker-helmet margin PASS'),
 ('Only proposed3mm private margins','Only proposed2mm thicker-proxy private margin'),
 ("scope='Actual120 nominal goals versus unchanged head and helmet at649 times.","proxy_closed=True,positive_volume_m3=volume,scope='Actual120 nominal goals versus retained thicker helmet proxy at649 times.")]
for old,new in edits:
 assert code.count(old)>=1,old
 code=code.replace(old,new)
exec(compile(code,str(base),'exec'),globals())
