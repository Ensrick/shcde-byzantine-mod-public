"""Bounded elevation audit: no body edits or scene save."""
import bpy,json,sys,math
from pathlib import Path
from mathutils import Vector
H=Path(__file__).resolve().parent;R=H.parents[2]
sys.path[:0]=[str(R/'art/tools'),str(R/'art/shared_gear/recurve_bow')]
import gear_kit as gk,recurve_bow as rb
m=json.loads((H.parent/'design_r39/manifest.json').read_text())
bpy.ops.wm.open_mainfile(filepath=m['candidate'])
rb.MODEL_BLEND=Path(m['native_bow_source']);rb.MODEL_DATA=Path(m['native_bow_data'])
names=[m['bow_object'],'Mameluke_R38_Curved_Leather_Bow_Case','Mameluke_R38_Bow_Case_Rolled_Lip','Mameluke_R38_BR_Braced_Bowstring']
bow=bpy.data.objects[names[0]];rb.use_model(bow,'bow','cavalry')
targets=[bpy.data.objects[n] for n in ('Mameluke_Dark_Metal_Lamellar_R8','Mameluke_Seljuk_Eagle_Shield_R28','Cataphract_R6_Front_Quarter_Armor','Cataphract_R7_Hind_Quarter_Armor')]
trees={o.name:gk.world_bvh(o) for o in targets};result=[]
for angle in (35,32,30,28,27):
    axis=(0,math.cos(math.radians(angle)),math.sin(math.radians(angle)))
    for dx in (0,.005,.010,.015,.020,.025,.030):
        world=gk.frame((.455+dx,.02,1.38),axis,(1,0,0),primary_axis='Z',secondary_axis='X')
        for name in names:bpy.data.objects[name].matrix_world=world
        bpy.context.view_layer.update()
        counts={}
        for o in (bow,bpy.data.objects[names[1]]):
            tree=gk.world_bvh(o);counts[o.name]={n:len(tree.overlap(t)) for n,t in trees.items()}
        result.append({'angle':angle,'dx':dx,'contacts':counts})
        if not sum(v for row in counts.values() for v in row.values()):
            print('## clear bow',angle,dx,flush=True)
(H/'elevation_outward_trials.json').write_text(json.dumps(result,indent=2))
