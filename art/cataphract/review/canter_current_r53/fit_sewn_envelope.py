"""Fit genuine sewn INPUT panels outside the complete moving horse surface."""
import numpy as np
from mathutils.bvhtree import BVHTree

def fit(targets,ob,pins,horse_samples,horse_faces):
    faces=[tuple(p.vertices) for p in ob.data.polygons if all(i in pins for i in p.vertices)]
    assert faces
    baseline=targets.copy();report=[]
    for phase in range(32):
        ht=BVHTree.FromPolygons(horse_samples[phase].tolist(),horse_faces)
        shifted=set();iterations=0
        while True:
            at=BVHTree.FromPolygons(targets[phase].tolist(),faces)
            pairs=at.overlap(ht)
            if not pairs:break
            iterations+=1;assert iterations<=60,('Sewn envelope fit did not converge',phase,len(pairs))
            ids={i for face,_ in pairs for i in faces[face]}
            for i in ids:
                if abs(baseline[phase,i,0])>.06:targets[phase,i,0]+=np.sign(baseline[phase,i,0])*.002
                else:targets[phase,i,2]+=.002
            shifted.update(ids)
        # Leave a small margin for final surface subdivision and armor thickness.
        for i in shifted:
            if abs(baseline[phase,i,0])>.06:targets[phase,i,0]+=np.sign(baseline[phase,i,0])*.020
            else:targets[phase,i,2]+=.012
        assert not BVHTree.FromPolygons(targets[phase].tolist(),faces).overlap(ht)
        change=float(np.linalg.norm(targets[phase]-baseline[phase],axis=1).max());assert change<.12
        report.append({'phase':phase,'fit_iterations':iterations,'shifted_sewn_vertices':len(shifted),'max_input_shift_m':change,'remaining_sewn_surface_pairs':0})
    return report
