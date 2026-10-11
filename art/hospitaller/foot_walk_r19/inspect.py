"""Read actual walk garments, attachment/pins and wind before any correction."""
import argparse
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent/'combat_ready_slash_r17'))
from common_r17 import *


def bounds(obj):
    points, _ = fit.evaluated(obj)
    data = np.array([list(v) for v in points])
    return dict(min=data.min(axis=0).tolist(), max=data.max(axis=0).tolist(), vertices=len(points))


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--source', type=Path, required=True)
    p.add_argument('--out', type=Path, required=True)
    a = p.parse_args(sys.argv[sys.argv.index('--')+1:])
    bpy.ops.wm.open_mainfile(filepath=str(a.source), load_ui=False, use_scripts=False)
    scene = bpy.context.scene
    frame(121)
    names = ['R9 | posed static mantle', 'R6 | fitted static cloak',
             'R18 | native mantle', 'R18 | native cloak',
             'R18 | frozen native mantle', 'R18 | frozen native cloak',
             'Foot R1 | body', 'R9 board | templar_heater']
    names += [o.name for o in scene.objects if o.name.startswith('Foot R1 | closed skin ')]
    objects = {}
    for name in names:
        obj = bpy.data.objects[name]
        record = dict(parent=obj.parent.name if obj.parent else None, parent_type=obj.parent_type,
            parent_bone=obj.parent_bone, hidden_render=obj.hide_render,
            matrix=[list(r) for r in obj.matrix_world], constraints=[], modifiers=[], groups=[])
        for c in obj.constraints:
            record['constraints'].append(dict(name=c.name,type=c.type,influence=c.influence,
                target=c.target.name if hasattr(c,'target') and c.target else None,
                bone=getattr(c,'subtarget',None)))
        for m in obj.modifiers:
            row=dict(name=m.name,type=m.type,viewport=m.show_viewport,render=m.show_render)
            if m.type=='ARMATURE':
                row['target']=m.object.name if m.object else None
            if m.type=='CLOTH':
                row['settings']={k:getattr(m.settings,k) for k in ('mass','quality','pin_stiffness',
                    'vertex_group_mass','air_damping','goal_friction','tension_stiffness',
                    'compression_stiffness','shear_stiffness','bending_stiffness','use_dynamic_mesh')}
                row['wind_collection']=m.settings.effector_weights.collection.name
                row['wind_weight']=m.settings.effector_weights.wind
                row['contact_collection']=m.collision_settings.collection.name
                row['contact_members']=[o.name for o in m.collision_settings.collection.objects]
            record['modifiers'].append(row)
        for group in obj.vertex_groups:
            weights=[g.weight for v in obj.data.vertices for g in v.groups if g.group==group.index]
            record['groups'].append(dict(name=group.name,count=len(weights),
                min=min(weights,default=0),max=max(weights,default=0),hard=sum(x>.99 for x in weights)))
        record['bounds']=bounds(obj)
        objects[name]=record
    winds=[dict(name=o.name,strength=o.field.strength,noise=o.field.noise,
                direction=list(o.matrix_world.to_3x3()@Vector((0,0,1))))
           for o in scene.objects if o.field and o.field.type=='WIND']
    samples=[]
    for f in (121,131,141,151,161):
        frame(f)
        samples.append(dict(frame=f,objects={n:bounds(bpy.data.objects[n]) for n in
            ('Foot R1 | body','R9 board | templar_heater','Helmet','R18 | frozen native mantle','R18 | frozen native cloak')}))
    dump(a.out,dict(source_sha256=sha(a.source),objects=objects,winds=winds,samples=samples))
    print('ACTUAL WALK INSPECTED',len(objects),'objects',len(winds),'wind fields',flush=True)


if __name__=='__main__':
    main()
