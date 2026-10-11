"""Native free-panel trial: narrow sewn support, actual surfaces, steady headwind."""
import sys
from pathlib import Path

import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'sword_inspection_idle_r12'))
from common import fit
from build_idle import smooth


def configure(obj,cloth,role):
    points,faces=fit.evaluated(bpy.data.objects['Foot R1 | body'])
    body=BVHTree.FromPolygons(points,faces,all_triangles=True)
    inverse=obj.matrix_world.inverted()
    adjustments=[]
    # Fit only the new initial seed. Native simulated output is never projected.
    for vertex in obj.data.vertices:
        point=obj.matrix_world@vertex.co
        closest,normal,_,distance=body.find_nearest(point)
        signed=(point-closest).dot(normal)
        if signed<.055 and distance<.30:
            target=closest+normal*.055
            adjustments.append((target-point).length)
            vertex.co=inverse@target
    top=max((obj.matrix_world@v.co).z for v in obj.data.vertices)
    original_group=obj.vertex_groups[cloth.settings.vertex_group_mass].index
    group=obj.vertex_groups.new(name='R19 | collar and front clasp only')
    weights=[]
    for vertex in obj.data.vertices:
        point=obj.matrix_world@vertex.co
        if role=='mantle':
            collar=abs(point.x)<.45 and point.z>top-.15
            clasp=abs(point.x)<.24 and point.y<.10 and point.z>top-.35
            weight=1. if collar or clasp else .12*smooth((point.z-top+.30)/.18)*(1-smooth((abs(point.x)-.40)/.30))
        else:
            original_weight=next((g.weight for g in vertex.groups if g.group==original_group),0)
            collar=original_weight>.9 and point.z>top-.20
            level=max(0,min(1,(point.z-.9)/2.8))
            weight=1. if collar else .08+.07*level
        if weight>1e-6:
            group.add([vertex.index],weight,'REPLACE')
        weights.append(weight)
    assert 4<sum(w>.99 for w in weights)<len(weights)*.15
    cloth.settings.vertex_group_mass=group.name
    cloth.settings.mass=.3
    cloth.settings.quality=16
    cloth.settings.pin_stiffness=20
    cloth.settings.goal_friction=0
    cloth.settings.air_damping=1
    for key in ('tension_stiffness','compression_stiffness','shear_stiffness'):
        setattr(cloth.settings,key,15)
    for key in ('tension_damping','compression_damping','shear_damping'):
        setattr(cloth.settings,key,5)
    cloth.settings.bending_stiffness=cloth.settings.bending_damping=.5
    if role=='cloak':
        cloth.settings.bending_stiffness=2
        sheath=bpy.data.objects['Foot R1 | short sheath']
        sheath.collision.thickness_outer=.16
        sheath.collision.cloth_friction=.05
    cloth.settings.use_dynamic_mesh=False
    for mod in obj.modifiers:
        if mod.type=='SMOOTH':
            mod.show_viewport=mod.show_render=False
    obj['r19_seed_fit_max']=max(adjustments,default=0)
    obj['r19_seed_fit_vertices']=len(adjustments)
    obj['r19_free_vertices']=sum(w<1e-6 for w in weights)
    print('R19 FREE PANEL',role,'hard',sum(w>.99 for w in weights),'free',obj['r19_free_vertices'],flush=True)
    return weights,top


source=HERE.parent/'quiet_idle_cloth_r14/cloth.py'
code=source.read_text()
changes={
    "scene.frame_set(1)\n    for obj in scene.objects:":
        "scene.frame_set(1)\n    approved = {role:bpy.data.objects['R12 | frozen native '+role].data.materials[0] for role in ('mantle','cloak')}\n    for role in ('mantle','cloak'):\n        bpy.data.objects['R12 | frozen native '+role].hide_render = True\n    for obj in scene.objects:",
    "(o.name.startswith('Foot R1 | closed skin ') or (not o.hide_render and o.name not in GARMENTS))":
        "(not o.hide_render and o.name not in GARMENTS and not o.name.startswith('Foot R1 | closed skin '))",
    "for role, name in zip(('mantle','cloak'), GARMENTS):\n        old =":
        "for role, name in zip(('mantle','cloak'), GARMENTS):\n        scene.frame_set(1)\n        old =",
    "obj.data = old.data.copy()\n        obj.name =":
        "obj.data = old.data.copy()\n        obj.data.materials[0] = approved[role]\n        obj.name =",
    "cloth.point_cache.use_disk_cache = True":"cloth.point_cache.use_disk_cache = False",
    "obj.name = 'R12 | native '+role":"obj.name = 'R19 | native '+role",
    "display.name = 'R12 | frozen native '+role":"display.name = 'R19 | frozen native '+role",
    "c.collision_quality, c.distance_min, c.self_distance_min = 8, .012, .01":
        "c.collision_quality, c.distance_min, c.self_distance_min = 12, .018, .003\n        c.self_friction = 2",
    "obj.collision.thickness_outer = .014":"obj.collision.thickness_outer = .035",
    "obj.collision.cloth_friction = .3":"obj.collision.cloth_friction = .2",
    "native_settings=copied,":"native_settings={k:list(getattr(cloth.settings,k)) if isinstance(v,list) else getattr(cloth.settings,k) for k,v in copied.items()},",
    "collision_settings=copied_collision,":"collision_settings={k:list(getattr(cloth.collision_settings,k)) if isinstance(v,list) else getattr(cloth.collision_settings,k) for k,v in copied_collision.items()},\n            seed_fit_max=obj['r19_seed_fit_max'], seed_fit_vertices=obj['r19_seed_fit_vertices'], free_vertices=obj['r19_free_vertices'],",
    "contact_override=dict(outer=.014, inner=.006, culling=False, friction=.3)":
        "contact_override=dict(outer=.035, inner=.006, culling=False, friction=.2, sheath_outer=.16, sheath_friction=.05)",
}
for before,after in changes.items():
    assert code.count(before)==1,before
    code=code.replace(before,after)
restore="m.show_viewport = m.show_render = True"
# Both native-source and frozen-display restores must leave smoothing disabled.
assert code.count(restore)==2,restore
code=code.replace(restore,"m.show_viewport = m.show_render = m.type != 'SMOOTH'")
begin="        old_group = obj.vertex_groups[cloth.settings.vertex_group_mass].index"
end="        cloth.settings.effector_weights.collection = effects"
assert code.count(begin)==code.count(end)==1
first,last=code.index(begin),code.index(end)
code=code[:first]+"        weights, seam = configure(obj, cloth, role)\n"+code[last:]
namespace=dict(__file__=str(source),__name__='r19_free_native_cloth',configure=configure)
exec(compile(code,str(source),'exec'),namespace)
namespace['main']()
