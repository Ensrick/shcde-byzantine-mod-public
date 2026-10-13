"""Read the exact saved native-stage mantle physics before a mass-only replay."""
import json
import sys
from pathlib import Path

import bpy
from mathutils import Vector

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'combat_ready_slash_r17'))
from common_r17 import sha,dump

source=Path(sys.argv[sys.argv.index('--source')+1])
out=Path(sys.argv[sys.argv.index('--out')+1])
bpy.ops.wm.open_mainfile(filepath=str(source),load_ui=False,use_scripts=False)
obj=bpy.data.objects['R23 | native mantle']
cloth=next(m for m in obj.modifiers if m.type=='CLOTH')
settings=cloth.settings
group=obj.vertex_groups[settings.vertex_group_mass].index
weights=[next((g.weight for g in v.groups if g.group==group),0.) for v in obj.data.vertices]
fields=settings.effector_weights.collection
report=dict(source_sha256=sha(source),object=obj.name,
    mass=settings.mass,mass_description=settings.bl_rna.properties['mass'].description,
    pin_stiffness=settings.pin_stiffness,air_damping=settings.air_damping,
    gravity=list(bpy.context.scene.gravity),gravity_weight=settings.effector_weights.gravity,
    hard_pins=sum(w>.99 for w in weights),graded_pins=sum(0<w<=.99 for w in weights),free_vertices=sum(w==0 for w in weights),
    quality=settings.quality,collision_quality=cloth.collision_settings.collision_quality,
    effectors=[dict(name=o.name,type=o.field.type,strength=o.field.strength,noise=o.field.noise,
        world_direction=list(o.matrix_world.to_quaternion()@Vector((0,0,1)))) for o in fields.objects],
    colliders=[dict(name=o.name,enabled=o.collision.use,
        modifier_flags=[dict(viewport=m.show_viewport,render=m.show_render) for m in o.modifiers if m.type=='COLLISION'])
        for o in cloth.collision_settings.collection.objects],
    cache_baked=cloth.point_cache.is_baked,cache_range=[cloth.point_cache.frame_start,cloth.point_cache.frame_end])
dump(out,report)
print(json.dumps({k:v for k,v in report.items() if k!='colliders'},indent=2),flush=True)
