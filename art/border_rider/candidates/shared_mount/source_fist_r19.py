"""Restore the baked standing fist, not the inherited experimental B3 wrap.

Private headless candidate. Keep all meshes, weights and non-digit joint poses.
The source hand is the uniform-scale standing reference, not the raw glTF bind.
No assembly blend, sprites or installed assets are written.
"""
import sys,json,math
from pathlib import Path
import bpy,numpy as np
from mathutils import Matrix,Vector
HERE=Path(__file__).resolve().parent;sys.path.insert(0,str(HERE))
import bow_forearm_fit_r18 as fit
import bow_grip_proof_r18 as proof
base=fit.base;r14=fit.r14;audit=fit.audit
OUT=base.ART/'border_rider/review/source_fist_r19'
REFERENCE=base.ART/'shared_humanoid/candidates/uniform_scale/Byzantine_Spearman_UniformScale_CANDIDATE.blend'

def digits(p,side='l'):
    return [n for n in p.order if n.endswith('_'+side) and n.startswith(('index_','middle_','ring_','pinky_','thumb_'))]

def restore_pose(p,side='l'):
    """Top-down identity local digits recover the already-baked standing hand.

    Never use this on an arbitrary retargeted rig. validate_reference first.
    Shoulder, elbow, wrist and all non-digit world matrices stay unchanged.
    """
    out=p.clone();ds=digits(p,side)
    assert len(ds)==20,ds
    for n in ds:out.set(n,out.m[out.parent[n]]@out.rel[n])
    for n in out.order:
        if n not in ds:assert np.allclose(np.array(p.m[n]),np.array(out.m[n]),atol=2e-6),n
    for n in ds:assert np.allclose(np.array(out.basis([n])[n]),np.eye(4),atol=3e-6),n
    return out

def arm_signature():
    o=bpy.data.objects[base.warrior.ARMS]
    names={g.index:g.name for g in o.vertex_groups}
    return {'coordinates':[list(v.co) for v in o.data.vertices],
            'weights':[[[names[g.group],g.weight] for g in v.groups] for v in o.data.vertices],
            'faces':[list(p.vertices) for p in o.data.polygons]}

def source_hand_local(stage):
    # Visibility masks compact/reindex evaluated topology. Disable only those
    # for this source-coordinate comparison, then restore normal visibility.
    obj=bpy.data.objects[base.warrior.ARMS]
    flags=[(m,m.show_viewport) for m in obj.modifiers if m.type=='MASK']
    try:
        for m,v in flags:m.show_viewport=False
        bpy.context.view_layer.update()
        ev=obj.evaluated_get(bpy.context.evaluated_depsgraph_get());me=ev.to_mesh()
        names={g.index:g.name for g in obj.vertex_groups}
        hand=(stage.sc.rig.matrix_world@stage.sc.rig.pose.bones['hand_l'].matrix).inverted()
        try:
            # Exclude the wrist seam blended with the moving forearm. The
            # original fist core must be rigid in its own hand frame.
            ids=[v.index for v in me.vertices if sum(g.weight for g in v.groups if names[g.group].endswith('_l') and names[g.group].startswith(('hand_','index_','middle_','ring_','pinky_','thumb_')))>.9995]
            assert len(ids)>100
            return ids,np.array([tuple(hand@ev.matrix_world@me.vertices[i].co) for i in ids])
        finally:ev.to_mesh_clear()
    finally:
        for m,v in flags:m.show_viewport=v
        bpy.context.view_layer.update()

def reference_snapshot():
    assert Path(bpy.data.filepath).resolve()==REFERENCE.resolve()
    rig=bpy.data.objects[base.br.RIG]
    ref=base.br.Pose(rig).fk({})
    ds=digits(ref)
    rest={n:[list(r) for r in rig.data.bones['hand_l'].matrix_local.inverted()@rig.data.bones[n].matrix_local] for n in ds}
    # Read the evaluated source fist with all local transforms neutral.
    if rig.animation_data:rig.animation_data.action=None
    for p in rig.pose.bones:p.matrix_basis=Matrix.Identity(4)
    bpy.context.view_layer.update()
    class Holder:pass
    h=Holder();h.sc=Holder();h.sc.rig=rig
    ids,coords=source_hand_local(h)
    return {'source_sha256':base.sha(REFERENCE),'stored':arm_signature(),'rest':rest,
            'ids':ids,'hand_local_coordinates':coords.tolist()}

def validate_reference(stage,ref):
    cur=arm_signature();diff={k:cur[k]==ref['stored'][k] for k in cur}
    print('## R19 stored arm comparison',diff,flush=True)
    # Assembly adds outfit mask groups; compare all source deform weights,
    # leaving those extra non-deforming visibility selections out of the audit.
    source_names={n for row in ref['stored']['weights'] for n,w in row}
    cur['weights']=[[[n,w] for n,w in row if n in source_names] for row in cur['weights']]
    assert cur==ref['stored'],('Stored source hand mesh or weights changed',diff)
    rig=stage.sc.rig
    rest={n:[list(r) for r in rig.data.bones['hand_l'].matrix_local.inverted()@rig.data.bones[n].matrix_local] for n in ref['rest']}
    assert rest==ref['rest'],'Source hand rest frames changed'

def frame(stage,f,socket=None):
    old,_=fit.frame(stage,f,110.)
    out={**old,'pose':restore_pose(old['pose'])}
    if socket is not None:
        out['bow_m']=out['pose'].m['hand_l']@socket
        bit=stage.kit['bit'];head=f['hp']['Head']
        out['reins']=base.br.rein_path(head@bit[1],head@bit[-1],out['bow_m'].translation,out['bow_m'])
    return out

def main():
    OUT.mkdir(parents=True,exist_ok=True)
    ref=reference_snapshot()
    stage,frames,frozen=r14.prepare();validate_reference(stage,ref)
    old,_=fit.frame(stage,frames[0],110.)
    new=frame(stage,frames[0]);r14.apply(stage,new)
    ids,coords=source_hand_local(stage)
    assert ids==ref['ids']
    delta=float(np.max(np.abs(coords-np.array(ref['hand_local_coordinates']))))
    assert delta<3e-6,delta
    ds=digits(old['pose']);basis=old['pose'].basis(ds)
    angles={n:math.degrees(basis[n].to_quaternion().angle) for n in ds}
    print('## R19 actual source fist recovered',len(ids),'vertices; delta',delta,'B3 rotations',json.dumps(angles),flush=True)
    base.rs.setup_render(base.CFG,24);base.rs.setup_lights(base.CFG,base.CFG['lighting']['preset']);bpy.context.scene.render.threads=2
    cam=base.hc.gk.ensure_camera('R19_Source_Fist_Review')
    visibility={o.name:o.hide_render for o in bpy.context.scene.objects if o.type=='MESH'}
    target=stage.sc.rig.matrix_world@old['bow_m'].translation
    for prefix,f in [('inherited',old),('restored',new)]:
        for name,hidden in visibility.items():bpy.data.objects[name].hide_render=hidden
        r14.apply(stage,f)
        for name in visibility:bpy.data.objects[name].hide_render=name!=base.warrior.ARMS
        for name,d in {'front_left':(-1,1,-.18),'palm':(1,1,-.18)}.items():
            base.hc.gk.aim_camera(cam,target,Vector(d),.30)
            base.hc.gk.render_png(cam,OUT/f'{prefix}_hand_{name}.png',(720,720))
            print('## R19 rendered',prefix,name,flush=True)
    for name,hidden in visibility.items():bpy.data.objects[name].hide_render=hidden
    for rel,sha in frozen.items():assert base.sha(base.REPO/rel)==sha,rel
    (OUT/'diagnosis.json').write_text(json.dumps({'source':str(REFERENCE),'source_sha256':ref['source_sha256'],
        'reference':'Baked standing source-derived fist; not raw glTF bind pose',
        'selected_hand_vertices':len(ids),'reference_hand_local_max_error_m':delta,
        'inherited_extra_digit_rotations_deg':angles,'source_sha256_inputs':frozen,
        'stored_arm_mesh_weights_and_hand_relative_rest_unchanged':True,
        'status':'Source-fist recovery diagnostic; original old socket invalid after recovery; no install'},indent=2))

if __name__=='__main__':main()
