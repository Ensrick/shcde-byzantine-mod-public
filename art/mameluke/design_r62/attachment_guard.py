"""Measure rigid attachment error in world meters, without inverse amplification."""
import numpy as np

LIMIT_M=5e-5  # 0.05 mm; recorded native TRS conversion is under 0.02 mm.

def measure(obj,expected):
    points=np.array([v.co[:] for v in obj.data.vertices],dtype=np.float64)
    assert len(points)>0,('Empty attachment mesh',obj.name)
    points=np.column_stack((points,np.ones(len(points))))
    actual=np.array(obj.matrix_world,dtype=np.float64)
    wanted=np.array(expected,dtype=np.float64)
    assert np.isfinite(actual).all() and np.isfinite(wanted).all()
    errors=np.linalg.norm((points@(actual-wanted).T)[:,:3],axis=1)
    worst=int(errors.argmax())
    return dict(object=obj.name,vertices=len(points),worst_vertex=worst,max_world_vertex_error_m=float(errors[worst]),limit_m=LIMIT_M)

def require(row):
    assert row['max_world_vertex_error_m']<=LIMIT_M,('Rigid mount moved',row)

def reject_injected_movement(obj,expected):
    # The check must distinguish rounding from real translation/rotation.
    from mathutils import Matrix
    source=obj.matrix_world.copy()
    trials=[]
    for name,delta in [('1mm_translation',Matrix.Translation((.001,0,0))),('1degree_rotation',Matrix.Rotation(np.pi/180,4,'Z'))]:
        obj.matrix_world=delta@source
        row=measure(obj,expected)
        try:require(row)
        except AssertionError:row['rejected']=True
        else:raise AssertionError(('Injected drift was accepted',name,row))
        row['injection']=name;trials.append(row)
    obj.matrix_world=source
    require(measure(obj,expected))
    return trials
