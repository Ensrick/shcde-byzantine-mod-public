"""R93: shoulder/collar clearance for the approved R92 cape (round shield).

Diagnosis (diagnose_collar_r93.py, diagnose_hulls_r93.py on R92): the loop's
armour crossings are the cape's front edges against the leather strips and
shoulder pieces during the draw. 1,662 of 3,225 raw crossing pairs hit armour
outside every collision hull (the bow-arm strips swing forward, out of the
rest-cut shoulder hull), and 1,471 have the cloth inside the left-shoulder
hull, which mixes chest and arm vertices and stretches into a wedge when the
arm comes forward. The armour has no usable bone weights (probe_armour_groups_r93.py).

Fix, colliders only. First try (arm hulls by nearest arm-skin segment) failed
its own guard: those hulls were not rigid (worst rigid-fit residual 0.37-0.44 m)
and pushed the input fit to 99.5 mm (limit 90 mm); numbers in the R93 README.
Second try: armour vertices that move relative to the chest during the captured
shot (more than MOVING_M) and sit outside the neck column (|x| above ARM_X in
the rest chest frame) leave the torso/shoulder/hood hulls, which become nearly
rigid (shoulders 3 cm residual against 18-30 cm in R92). The faces made only of
those moving vertices become one exact keyed collider surface (invisible to
camera and shadows), like the exact horse/shield/quiver/spear colliders, and is
not part of the pre-physics input fit. The approved R92 capture, garment, solver
settings, round shield and approved motion are reused unchanged.
Second try result: armour crossings 3,425 (R92 131), seam 371 mm; the shrunken
hulls opened holes the thin exact surface could not close (try2_* files).
Third try (variant 'add', default): R92's hulls unchanged, so the input fit and
starting drape equal the approved R92, plus the exact moving arm armour surface.

From the repository root, one stage per headless Blender run:
  run_blender.ps1 -Blend art/border_rider/review/mantle_round_r92/_work/segmented/riding_shot_capture.blend `
      -Script art/border_rider/candidates/shared_mount/mantle_collar_r93.py -ScriptArgs refit
  run_blender.ps1 -Blend art/border_rider/review/collar_clearance_r93/_work/segmented/riding_full_cycles6.blend `
      -Script art/border_rider/candidates/shared_mount/mantle_collar_r93.py -ScriptArgs loop
Then: py -3 art/border_rider/candidates/shared_mount/compose_round_r92.py riding_loop collar_clearance_r93
"""
import sys,json,shutil
from pathlib import Path
import bpy,numpy as np
from mathutils import Vector
from mathutils.kdtree import KDTree
HERE=Path(__file__).resolve().parent;sys.path.insert(0,str(HERE))
import mantle_motion_r89 as recipe
import refit_saved_mantle_r89 as refit
import loop_mantle_r89 as loop
base=recipe.base
R92=HERE.parents[1]/'review/mantle_round_r92'
OUT=HERE.parents[1]/'review/collar_clearance_r93';WORK=OUT/'_work/segmented'
MOVING_M=.03
ARM_X=.12
REPORT={}
MOVING=[]
VARIANT=['add']

def residual(states,ids):
    # Worst rigid-fit residual of a vertex set across the samples (hull distortion).
    a=states[0][ids].astype(np.float64);worst=0.
    for row in states:
        b=row[ids].astype(np.float64);ac=a.mean(axis=0);bc=b.mean(axis=0)
        u,d,vt=np.linalg.svd((a-ac).T@(b-bc));r=vt.T@u.T
        if np.linalg.det(r)<0:vt[-1]*=-1;r=vt.T@u.T
        worst=max(worst,float(np.linalg.norm((a-ac)@r.T+bc-b,axis=1).max()))
    return worst

def arm_selections(selections,armor,armstates,co,transforms):
    states=np.asarray(armstates)
    n=min(len(states),len(transforms))
    rest=states[0]
    deviation=np.zeros(len(rest))
    for t in range(n):
        inv=np.array(transforms[t].inverted())
        local=states[t]@inv[:3,:3].T+inv[:3,3]
        deviation=np.maximum(deviation,np.linalg.norm(local-rest,axis=1))
    moving=(deviation>MOVING_M)&(np.abs(co[:,0])>ARM_X)
    taken=np.flatnonzero(moving)
    out={role:np.setdiff1d(ids,taken) for role,ids in selections.items()}
    MOVING[:]=list(map(int,taken))
    if VARIANT[0]=='add':out=selections
    REPORT.update(variant=VARIANT[0],moving_threshold_m=MOVING_M,arm_x_m=ARM_X,moving_vertices=int(moving.sum()),
        max_chest_relative_motion_m=float(deviation.max()),
        hulls={role:dict(vertices=int(len(ids)),max_rigid_residual_m=residual(states[:n],np.asarray(ids,dtype=int)))
            for role,ids in out.items()},
        r92_hulls={role:dict(vertices=int(len(ids)),max_rigid_residual_m=residual(states[:n],np.asarray(ids,dtype=int)))
            for role,ids in selections.items()})
    print('## R93 armour hulls',{k:(v['vertices'],round(v['max_rigid_residual_m'],4)) for k,v in REPORT['hulls'].items()},flush=True)
    print('## R93 R92 hulls',{k:(v['vertices'],round(v['max_rigid_residual_m'],4)) for k,v in REPORT['r92_hulls'].items()},flush=True)
    return out

def arm_surface(enable,armor,armstates,clock):
    moving=set(MOVING);assert moving
    faces=[tuple(p.vertices) for p in armor.data.polygons if all(i in moving for i in p.vertices)]
    used=sorted({i for f in faces for i in f});index={old:new for new,old in enumerate(used)}
    mesh=bpy.data.meshes.new('BR_R93_Moving_Arm_Armour_Collider')
    mesh.from_pydata([tuple(armstates[0][i]) for i in used],[],[tuple(index[i] for i in f) for f in faces])
    obj=bpy.data.objects.new('BR_R93_Moving_Arm_Armour_Collider',mesh);bpy.context.scene.collection.objects.link(obj)
    recipe.keys(obj,[np.asarray(row)[used] for row in armstates],clock)
    for flag in ('visible_camera','visible_diffuse','visible_glossy','visible_transmission','visible_volume_scatter','visible_shadow'):
        setattr(obj,flag,False)
    obj['role']='R93 exact armour faces that move with the arms; collision only'
    enable(obj,'exact moving arm armour surface')
    REPORT.update(arm_surface=dict(vertices=len(used),faces=len(faces),
        max_rigid_residual_m=residual(np.asarray(armstates),np.asarray(used,dtype=int))))
    print('## R93 exact moving arm armour collider',len(used),'vertices',len(faces),'faces',flush=True)

def main():
    args=sys.argv[sys.argv.index('--')+1:];stage=args[0];assert stage in ('refit','loop')
    if len(args)>1:VARIANT[0]=args[1]
    assert VARIANT[0] in ('add','split')
    assert (OUT/'_work').exists(),'create the _work junction to D: first'
    for module in (recipe,refit,loop):module.OUT=OUT;module.WORK=WORK
    if stage=='refit':
        WORK.mkdir(parents=True,exist_ok=True)
        # Reuse R92's hash-linked capture: the loader finds its receipt here.
        shutil.copyfile(R92/'riding_shot_capture_receipt.json',OUT/'riding_shot_capture_receipt.json')
        refit.ARMOUR_SELECTIONS=arm_selections;refit.EXTRA_COLLIDERS=arm_surface
        sys.argv[sys.argv.index('--')+1]='round';refit.main()
        (OUT/'collider_split.json').write_text(json.dumps(REPORT,indent=2),encoding='utf-8')
    else:
        loop.main()
    print('## R93 stage complete',stage,flush=True)

if __name__=='__main__':main()
