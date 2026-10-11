"""Observed geometric cutting plane and tip path, not a hand-bone proxy."""
import argparse
import sys
from pathlib import Path

sys.path.insert(0,str(Path(__file__).resolve().parent))
from common_r17 import *


def main():
    p=argparse.ArgumentParser()
    p.add_argument('--source',type=Path,required=True)
    p.add_argument('--out',type=Path,required=True)
    a=p.parse_args(sys.argv[sys.argv.index('--')+1:])
    b=json.loads(a.source.with_name('build.json').read_text())
    assert sha(a.source)==b['candidate_sha256']
    bpy.ops.wm.open_mainfile(filepath=str(a.source),load_ui=False,use_scripts=False)
    blade=bpy.data.objects[SWORD[0]]
    frame(221)
    world,faces=fit.evaluated(blade)
    points=np.array([list(v) for v in world])
    guard_points,_=fit.evaluated(bpy.data.objects[SWORD[1]])
    grip=np.mean([list(v) for v in guard_points],axis=0)
    eigenvalues,vectors=np.linalg.eigh(np.cov(points.T))
    axis=Vector(vectors[:,-1])
    if axis.dot(Vector(points.mean(axis=0)-grip))<0:
        axis.negate()
    projection=points@np.array(axis)
    tip=Vector(points[projection>projection.max()-.03].mean(axis=0))
    center=Vector(points.mean(axis=0))
    flat=Vector(vectors[:,0])
    inverse=blade.matrix_world.inverted()
    local_tip=inverse@tip
    local_center=inverse@center
    local_axis=blade.matrix_world.to_3x3().inverted()@axis
    local_flat=blade.matrix_world.to_3x3().inverted()@flat
    rows=[]
    for f in range(221,282):
        frame(f)
        matrix=blade.evaluated_get(bpy.context.evaluated_depsgraph_get()).matrix_world
        tip=matrix@local_tip
        axis=(matrix.to_3x3()@local_axis).normalized()
        flat=(matrix.to_3x3()@local_flat).normalized()
        edge=flat.cross(axis).normalized()
        rows.append(dict(frame=f,tip=list(tip),blade_axis=list(axis),flat_normal=list(flat),
            cutting_edge_axis=list(edge),center=list(matrix@local_center)))
    steps=[]
    for before,after in zip(rows,rows[1:]):
        velocity=(Vector(after['tip'])-Vector(before['tip']))*30
        axis=Vector(before['blade_axis'])
        axial=abs(velocity.dot(axis))
        sideways=(velocity-axis*velocity.dot(axis)).length
        steps.append(dict(frame=after['frame'],speed_native_units_s=velocity.length,
            axial_native_units_s=axial,lateral_native_units_s=sideways,
            edge_direction_native_units_s=abs(velocity.dot(Vector(before['cutting_edge_axis']))),
            out_of_plane_native_units_s=abs(velocity.dot(Vector(before['flat_normal'])))))
    dump(a.out,dict(candidate_sha256=sha(a.source),frames=rows,steps=steps,
        blade_vertices=len(points),tip_vertices=int((projection>projection.max()-.03).sum()),
        pca_eigenvalues=list(eigenvalues),maximum_tip_speed=max(s['speed_native_units_s'] for s in steps),
        limitations='PCA resolves blade axis/flat, not bevel sharpness; velocities use native scene coordinates, not calibrated human speed. Physical swept contacts and pixels remain separate. No game hit-timing claim.'))
    print('ACTUAL BLADE PATH RECORDED',len(rows),flush=True)


if __name__=='__main__':
    main()
