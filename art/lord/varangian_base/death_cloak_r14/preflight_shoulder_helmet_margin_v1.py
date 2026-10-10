"""No physics: can actual43 goals tolerate a thicker private helmet margin?"""
import bpy,json,sys,hashlib,numpy as np
from pathlib import Path
from mathutils import Vector
here=Path(__file__).parent;sys.path.insert(0,str(here.parents[2]/'tools'))
import gear_kit as gk
folder=Path(bpy.data.filepath).parent;cloth=bpy.data.objects['Lord_R14_Unified_Native_Cloth'];cl=next(m for m in cloth.modifiers if m.type=='CLOTH');group=cloth.vertex_groups[cl.settings.vertex_group_mass]
pins=sorted({v.index for v in cloth.data.vertices for g in v.groups if g.group==group.index and g.weight>0});assert len(pins)==43
helmet=bpy.data.objects['Lord_Helmet_Cylinder.001']
for ob in bpy.context.scene.objects:
    for m in ob.modifiers:
        if m.type=='CLOTH':m.show_viewport=False
minimum=1e9;worst=None;bad=[]
for step in range(649):
    frame=120+step/2;bpy.context.scene.frame_set(int(frame),subframe=frame-int(frame));bpy.context.view_layer.update()
    tree=gk.world_bvh(helmet);points,_=gk.world_mesh(cloth)
    for index in pins:
        distance=float(tree.find_nearest(Vector(points[index]))[3])
        if distance<minimum:minimum=distance;worst=dict(frame=frame,index=index)
        if distance<.015:bad.append(dict(frame=frame,index=index,distance=distance))
    if step%100==0:print('## Helmet15mm goal margin',step,649,'bad',len(bad),flush=True)
receipt=dict(setup_sha256=hashlib.sha256(Path(bpy.data.filepath).read_bytes()).hexdigest(),samples=649,pins=43,
    required_margin_m=.015,proposed_helmet_outer_m=.010,cloth_distance_m=.002,display_shell_half_thickness_m=.001,spare_margin_m=.002,
    minimum_helmet_distance_m=minimum,worst=worst,unsafe=bad,pass_margin=not bad,
    scope='Actual43 saved goal points versus actual unchanged helmet at649 times.15mm clearance supports a10mm private collision margin plus cloth2mm/shell1mm/spare2mm. Not a cloth simulation pass or other-body gate.')
(folder/'helmet_margin_preflight.json').write_text(json.dumps(receipt,indent=2));print('## Helmet margin complete',not bad,minimum,flush=True)
