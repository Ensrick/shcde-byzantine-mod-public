"""Read-only anatomical bind audition; no garment cache or rig edits."""
import argparse
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from feedback import dump,fit,frame,self_pairs,sha
from geometry import contacts


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--source',type=Path,required=True)
    parser.add_argument('--mask',type=Path,required=True)
    parser.add_argument('--out',type=Path,required=True)
    args=parser.parse_args(sys.argv[sys.argv.index('--')+1:])
    assert not args.out.exists()
    assert sha(args.source)=='d2f1a74479c4164f8a35df33d6f7cad14d2f213d99a5ab5e0e723efe29cfe9e9'
    bpy.ops.wm.open_mainfile(filepath=str(args.source),load_ui=False,use_scripts=False)
    for item in bpy.context.scene.objects:
        for mod in item.modifiers:
            if mod.type=='CLOTH':
                mod.show_viewport=mod.show_render=False
    frame(1)
    source=bpy.data.objects['R26 | native mantle']
    obj=source.copy()
    obj.data=source.data.copy()
    obj.name='R26 | collar bone probe only'
    bpy.context.scene.collection.objects.link(obj)
    for mod in obj.modifiers:
        mod.show_viewport=mod.show_render=False
    original=np.array([list(v.co) for v in obj.data.vertices],dtype=np.float32)
    data=np.load(args.mask)
    assert np.array_equal(original,data['original'])
    mask=data['mask']
    rig=bpy.data.objects['Templar']
    bones=['mixamorig:Neck','mixamorig:Head']
    reference={name:fit.world(rig,rig.pose.bones[name]).inverted() for name in bones}
    world1=[obj.matrix_world@v.co for v in obj.data.vertices]
    cloth=next(m for m in obj.modifiers if m.type=='CLOTH')
    group=obj.vertex_groups[cloth.settings.vertex_group_mass].index
    hard={v.index for v in obj.data.vertices if any(g.group==group and g.weight>=.999 for g in v.groups)}
    faces=[tuple(p.vertices) for p in obj.data.polygons]
    hard_faces=[face for face in faces if set(face)<=hard]
    edges=data['edges']
    rest=data['rest_lengths']
    frame(161)
    old=np.array([list(obj.matrix_world@Vector(p)) for p in original])
    inverse=obj.matrix_world.inverted()
    fixtures=[bpy.data.objects['R26 | actual contact Helmet'],bpy.data.objects['R26 | actual contact Foot R1 | body']]
    targets={o.name:fit.evaluated(o) for o in fixtures}
    trees={name:BVHTree.FromPolygons(*mesh,all_triangles=True) for name,mesh in targets.items()}
    rows=[]
    for name in bones:
        transport=fit.world(rig,rig.pose.bones[name])@reference[name]
        moved=np.array([list(transport@p) for p in world1])
        for amount in (0.,.25,.50,.75,1.):
            weight=mask[:,None]*amount
            new=old*(1.-weight)+moved*weight
            coords=np.array([list(inverse@Vector(p)) for p in new],dtype=np.float32)
            obj.data.vertices.foreach_set('co',coords.ravel())
            obj.data.update()
            fit.update()
            actual=fit.evaluated(obj)
            checks={target:contacts(actual[0],hard_faces,set(range(len(old)))-hard,*mesh,margin=.009)
                    for target,mesh in targets.items()}
            gaps={target:min(tree.find_nearest(actual[0][i])[3] for i in hard) for target,tree in trees.items()}
            ratio=np.linalg.norm(new[edges[:,1]]-new[edges[:,0]],axis=1)/rest
            row=dict(bone=name,blend=amount,goal_world_shift=float(np.linalg.norm(new-old,axis=1).max()),
                     rest_edge_range=[float(ratio.min()),float(ratio.max())],hard_vertex_gap=gaps,
                     hard_faces={target:dict(crossings=r['free_crossings'],shell=len(r['shell_deficits'])) for target,r in checks.items()},
                     self_pairs=len(self_pairs(*actual)),
                     clear=bool(all(r['clear'] for r in checks.values()) and min(gaps.values())>=.009-1e-5 and .80<=ratio.min() and ratio.max()<=1.20))
            rows.append(row)
            print('R26 COLLAR BONE SCREEN',row,flush=True)
    dump(args.out,dict(source_sha256=sha(args.source),mask_sha256=sha(args.mask),rows=rows,
         boundary='Known failed pose161 only; source bones and original data untouched. Anatomical input transport audition, not output projection or accepted bind.'))


if __name__=='__main__':
    main()
