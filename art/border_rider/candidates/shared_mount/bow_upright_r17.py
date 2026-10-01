"""R17: stand the accepted palm-facing bow upright about its fixed grip."""
import sys,json,math
from pathlib import Path
import bpy
import numpy as np
from mathutils import Vector,Matrix
HERE=Path(__file__).resolve().parent;sys.path.insert(0,str(HERE))
import bow_palm_r16 as r16
r14=r16.r14;base=r16.base;r12=r16.r12
OUT=base.ART/'border_rider'/'review'/'bow_upright_r17'

def accepted(stage,f):return r16.tilt(stage,f,100.,12.,0.)

def straighten(stage,f,blend=1.,clearance_roll=0.):
    old=accepted(stage,f);m=old['bow_m'];axis=m.to_3x3().col[2].normalized()
    # Upright in actor coordinates, not a camera-dependent 2D rotation. Transport
    # the accepted string side without adding a separate axial roll.
    delta=axis.rotation_difference(Vector((0,0,1)))
    delta=delta.__class__((1,0,0,0)).slerp(delta,blend)
    rotation=delta.to_matrix().to_4x4();bow=Matrix.Translation(m.translation)@rotation@Matrix.Translation(-m.translation)@m
    bow=bow@Matrix.Rotation(math.radians(clearance_roll),4,'Z')
    out={**old,'bow_m':bow}
    bit=stage.kit['bit'];head=f['hp']['Head']
    out['reins']=base.br.rein_path(head@bit[1],head@bit[-1],bow.translation,bow)
    assert (bow.translation-m.translation).length<1e-6
    assert out['pose'] is f['pose']
    return out

def main():
    mode=sys.argv[sys.argv.index('--')+1] if '--' in sys.argv else 'proof'
    OUT.mkdir(parents=True,exist_ok=True)
    stage,frames,frozen=r14.prepare()
    frozen.update({str(Path(r16.__file__).relative_to(base.REPO)):base.sha(Path(r16.__file__)),
                   str(Path(r16.ge.__file__).relative_to(base.REPO)):base.sha(Path(r16.ge.__file__)),
                   str(Path(__file__).relative_to(base.REPO)):base.sha(Path(__file__))})
    r14.apply(stage,frames[0]);a=r16.anatomy(stage,frames[0])
    protected={o.name:r12.fingerprint(o.data) for o in [stage.kit['tack'],stage.kit['quiver'],stage.kit['bow'],stage.kit['bow_string'],base.warrior._STATE['source'],stage.sc.horse_mesh,bpy.data.objects[base.warrior.ARMS]]}
    materials={m.name:r14.r6.material_signature(m) for m in base.warrior._STATE['source'].data.materials}
    if mode=='fit':
        attempts=[];chosen=None
        for deg in (5.,10.,15.,20.,-5.,-10.,-15.):
            rows=[]
            for f in frames:
                r14.apply(stage,f);current=r16.anatomy(stage,f)
                row=r16.measure(stage,straighten(stage,f,clearance_roll=deg),current)
                rows.append({'phase':f['p'],**row})
            hits=max(sum(v for k,v in r.items() if k.endswith('_pairs') and k!='bow_visible_hands_pairs') for r in rows)
            attempts.append({'clearance_roll_deg':deg,'max_non_grip_pairs':hits,'checks':rows})
            print('## R17 fit',deg,hits,flush=True)
            if hits==0:chosen=deg;break
        assert chosen is not None,'No sampled upright roll clears the sleeve; retain accepted R16'
        for rel,sha in frozen.items():assert base.sha(base.REPO/rel)==sha,rel
        (OUT/'fit.json').write_text(json.dumps({'chosen_roll_deg':chosen,'attempts':attempts,'source_sha256':frozen},indent=2));return
    fit=json.loads((OUT/'fit.json').read_text()) if (OUT/'fit.json').exists() else None
    clearance=fit['chosen_roll_deg'] if fit else 0.
    checks=[]
    for f in frames:
        old=accepted(stage,f);r14.apply(stage,old)
        before={b.name:np.array(b.matrix) for b in stage.sc.rig.pose.bones}
        current=r16.anatomy(stage,old);new=straighten(stage,f,clearance_roll=clearance)
        row=r16.measure(stage,new,current)
        bone_delta=max(float(np.max(np.abs(before[b.name]-np.array(b.matrix)))) for b in stage.sc.rig.pose.bones)
        assert bone_delta<1e-7
        axis=new['bow_m'].to_3x3().col[2].normalized();assert axis.angle(Vector((0,0,1)))<1e-4
        row.update(phase=f['p'],bone_matrix_delta=bone_delta,
                   shaft_up_angle_deg=math.degrees(axis.angle(Vector((0,0,1)))),
                   string_side_actor=list((new['bow_m'].to_3x3()@Vector((0,-1,0))).normalized()))
        checks.append(row)
    print('## R17 maxima',json.dumps({k:max(r[k] for r in checks) for k in checks[0] if k.endswith('_pairs')}),flush=True)
    base.rs.setup_render(base.CFG,20);base.rs.setup_lights(base.CFG,base.CFG['lighting']['preset']);bpy.context.scene.render.threads=2
    cam=base.hc.gk.ensure_camera('R17_Upright_Bow_Review')
    target=(Vector(a['wrist'])+Vector(a['elbow'])+Vector(a['grip']))/3
    views={'front':(0,1,-.08),'left':(-1,0,-.15),'front_left':(-1,1,-.22)}
    for prefix,f in [('before',accepted(stage,frames[0])),('after',straighten(stage,frames[0],clearance_roll=clearance))]:
        r14.apply(stage,f)
        for view,d in views.items():
            base.hc.gk.aim_camera(cam,stage.sc.rig.matrix_world@target,Vector(d),1.28)
            base.hc.gk.render_png(cam,OUT/f'{prefix}_{view}.png',(640,640))
            print('## R17 rendered',prefix,view,flush=True)
        base.hc.gk.aim_camera(cam,Vector((0,0,1.4)),Vector((-1,1,-.35)),3.9)
        base.hc.gk.render_png(cam,OUT/f'{prefix}_whole.png',(640,640))
    for name,sha in protected.items():assert r12.fingerprint(bpy.data.objects[name].data)==sha,name
    for m in base.warrior._STATE['source'].data.materials:assert r14.r6.material_signature(m)==materials[m.name],m.name
    for rel,sha in frozen.items():assert base.sha(base.REPO/rel)==sha,rel
    (OUT/'manifest.json').write_text(json.dumps({'baseline':'R16 bow facing approved for continuation by author',
        'operation':'Minimal rigid tilt about unchanged grip aligns +Z handle axis to actor vertical; transport string side.',
        'clearance_roll_deg':clearance,
        'checks':checks,'source_sha256':frozen,'protected_meshes':protected,'materials':materials,
        'author_review':'pending','installed':False},indent=2))

if __name__=='__main__':main()
