"""Review the complete forearm grip correction; protect the original fingers."""
import sys,json
from pathlib import Path
import bpy
import numpy as np
from mathutils import Vector
HERE=Path(__file__).resolve().parent;sys.path.insert(0,str(HERE))
import bow_forearm_fit_r18 as fit
audit=fit.audit;r17=fit.r17;r16=fit.r16;r14=fit.r14;base=fit.base;r12=fit.r12;OUT=fit.OUT

def hand_local(stage):
    o=bpy.data.objects[base.warrior.ARMS];names={g.index:g.name for g in o.vertex_groups}
    ev=o.evaluated_get(bpy.context.evaluated_depsgraph_get());me=ev.to_mesh()
    hand=(stage.sc.rig.matrix_world@stage.sc.rig.pose.bones['hand_l'].matrix).inverted()
    try:
        ids=[v.index for v in me.vertices if sum(g.weight for g in v.groups if names[g.group].endswith('_l') and names[g.group].startswith(('hand_','index_','middle_','ring_','pinky_','thumb_')))>.35]
        assert len(ids)>100
        return ids,np.array([tuple(hand@ev.matrix_world@me.vertices[i].co) for i in ids])
    finally:ev.to_mesh_clear()

def main():
    stage,frames,frozen=r14.prepare()
    for path in (Path(fit.__file__),Path(audit.__file__),Path(r17.__file__),Path(r16.__file__),Path(audit.gq.__file__),Path(__file__)):
        frozen[str(path.relative_to(base.REPO))]=base.sha(path)
    protected={o.name:r12.fingerprint(o.data) for o in [stage.kit['tack'],stage.kit['quiver'],stage.kit['bow'],stage.kit['bow_string'],base.warrior._STATE['source'],stage.sc.horse_mesh,bpy.data.objects[base.warrior.ARMS]]}
    materials={m.name:r14.r6.material_signature(m) for m in base.warrior._STATE['source'].data.materials}
    selection=r14.r9.r8.r7.selection()
    checks=[]
    for f in frames:
        r14.apply(stage,r17.accepted(stage,f));ids,before=hand_local(stage)
        oldcontacts=r14.r9.r8.r7.contacts(selection)
        new,rep=fit.frame(stage,f,110.,(0.,0.,0.));r14.apply(stage,new)
        newids,after=hand_local(stage);assert ids==newids
        shape_delta=float(np.max(np.abs(after-before)));assert shape_delta<2e-6,shape_delta
        _,points=audit.hand_vertices(stage);grip=audit.intrusion(stage,points,new['bow_m'])
        assert all(r['deepest_sampled_overlap_m']<=.00201 for r in grip.values()),grip
        a=r16.anatomy(stage,new);contacts=r16.measure(stage,new,a)
        assert all(v==0 for k,v in contacts.items() if k.endswith('_pairs') and k!='bow_visible_hands_pairs'),contacts
        arm=r14.r9.r8.r7.contacts(selection)
        assert arm['forearm_body_pairs']<=oldcontacts['forearm_body_pairs'],arm
        checks.append({'phase':f['p'],**rep,'evaluated_hand_shape_max_delta_m':shape_delta,
                       'selected_left_hand_vertices':len(ids),'grip':grip,'contacts':contacts,'arm_body':arm})
    print('## R18 full idle verified',len(checks),'hand shape delta',max(r['evaluated_hand_shape_max_delta_m'] for r in checks),'sampled grip depth mm',max(q['deepest_sampled_overlap_m']*1000 for r in checks for q in r['grip'].values()),flush=True)
    base.rs.setup_render(base.CFG,24);base.rs.setup_lights(base.CFG,base.CFG['lighting']['preset']);bpy.context.scene.render.threads=2
    cam=base.hc.gk.ensure_camera('R18_Actual_Grip_Review')
    variants=[('previous',r17.straighten(stage,frames[0],clearance_roll=10.)),('corrected',fit.frame(stage,frames[0],110.)[0])]
    views={'front':(0,1,-.12),'left':(-1,0,-.12),'front_left':(-1,1,-.18)}
    for prefix,f in variants:
        r14.apply(stage,f);target=stage.sc.rig.matrix_world@f['bow_m'].translation
        for view,d in views.items():
            base.hc.gk.aim_camera(cam,target,Vector(d),.34)
            base.hc.gk.render_png(cam,OUT/f'{prefix}_grip_{view}.png',(720,720))
            print('## R18 grip render',prefix,view,flush=True)
        base.hc.gk.aim_camera(cam,Vector((.05,-.1,1.78)),Vector((-1,1,-.2)),1.45)
        base.hc.gk.render_png(cam,OUT/f'{prefix}_arm.png',(720,720))
        # Isolated hand diagnostic exposes the original source shape; visibility
        # changes only in a transient review scene, never a production save.
        visibility={o.name:o.hide_render for o in bpy.context.scene.objects if o.type=='MESH'}
        for name in visibility:
            bpy.data.objects[name].hide_render=name!=base.warrior.ARMS
        base.hc.gk.aim_camera(cam,target,Vector((-1,1,-.18)),.34)
        base.hc.gk.render_png(cam,OUT/f'{prefix}_hand_only.png',(720,720))
        for name,hidden in visibility.items():bpy.data.objects[name].hide_render=hidden
    for name,sha in protected.items():assert r12.fingerprint(bpy.data.objects[name].data)==sha,name
    for m in base.warrior._STATE['source'].data.materials:assert r14.r6.material_signature(m)==materials[m.name],m.name
    for rel,sha in frozen.items():assert base.sha(base.REPO/rel)==sha,rel
    (OUT/'proof.json').write_text(json.dumps({'baseline':'R17 upright bow rejected for visible fist/grip problem',
        'operation':'21.6 degree forearm pronation; original wrist/finger local poses retained; source handle follows the fist, then a 1.58 degree upright correction.',
        'bow_roll_deg_from_r13':110.,'bow_local_shift_m':[0,0,0],'checks':checks,'source_sha256':frozen,
        'protected_meshes':protected,'materials':materials,'author_review':'pending','installed':False,
        'limits':'Sampled 31 mm cylinder penetration/contact audit and 32 idle poses. Thumb inherited without direct shaft contact; no perfect grasp or continuous clearance claimed.'},indent=2))

if __name__=='__main__':main()
