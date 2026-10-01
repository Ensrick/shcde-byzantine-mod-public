"""R16: identify palmar forearm from actual landmarks, then bow-only roll.

Never save the private source assembly. Diagnostic cameras are separate from
production. Original R13 arm/fingers/grip and all meshes/materials are protected.
"""
import sys,json,math
from pathlib import Path
import bpy
from mathutils import Vector,Matrix
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import bow_inward_r14 as r14
base=r14.base;r12=r14.r12
sys.path.insert(0,str(base.ART/'tools'))
import grip_enclosure as ge
OUT=base.ART/'border_rider'/'review'/'bow_palm_r16'

def anatomy(stage,f):
    p=f['pose'];w=p.head('hand_l');e=p.head('lowerarm_l')
    h=ge._hand_frame(w,{d:p.head(d+'_01_l') for d in ge.FINGERS},'l')
    # Check the sign independently with source finger curvature. No digit edits.
    curl=sum((p.head(d+'_03_l')-p.head(d+'_01_l') for d in ge.FINGERS),Vector())
    palm=h['palm'];curl_dot=curl.dot(palm)
    assert curl_dot>0,'Palm sign contradicts source curled fingers'
    fore=(w-e).normalized();volar=(palm-fore*palm.dot(fore)).normalized()
    # Distal forearm patch, not torso medial: find real sleeve surface by BVH ray.
    center=e*.35+w*.65
    outfit=base.bm.tree_of([base.warrior._STATE['display']])
    world=stage.sc.rig.matrix_world
    hit=outfit.ray_cast(world@(center+volar*.15),-(world.to_3x3()@volar).normalized(),.30)
    assert hit[0] is not None,'Missing actual volar sleeve surface'
    surface=world.inverted()@hit[0]
    g=f['bow_m'].translation;axis=f['bow_m'].to_3x3().col[2].normalized()
    string=(f['bow_m'].to_3x3()@Vector((0,-1,0))).normalized()
    toward=surface-g;toward-=axis*toward.dot(axis);toward.normalize()
    roll=math.degrees(math.atan2(axis.dot(string.cross(toward)),string.dot(toward)))
    return {'wrist':list(w),'elbow':list(e),'knuckles':{d:list(v) for d,v in h['knuckles'].items()},
            'palm_normal':list(palm),'finger_curl_palm_dot_m':curl_dot,
            'volar_forearm_normal':list(volar),'volar_sleeve_surface':list(surface),
            'grip':list(g),'shaft_axis':list(axis),'string_side':list(string),
            'roll_to_volar_sleeve_deg':roll}

def measure(stage,f,a):
    r14.apply(stage,f)
    row=r14.contacts(stage)
    row.pop('string_to_inner_proxy_mm')
    hit=base.bm.tree_of([stage.kit['bow_string']]).find_nearest(stage.sc.rig.matrix_world@Vector(a['volar_sleeve_surface']))
    row['string_to_calibrated_volar_patch_mm']=hit[3]*1000
    return row

def tilt(stage,f,roll,x=0.,y=0.):
    out=r14.adjust(stage,f,roll)
    out['bow_m']=out['bow_m']@Matrix.Rotation(math.radians(x),4,'X')@Matrix.Rotation(math.radians(y),4,'Y')
    # Recompute dependent rein endpoints from the same hand and bit anchors.
    bit=stage.kit['bit'];head=f['hp']['Head'];grip=out['bow_m'].translation
    out['reins']=base.br.rein_path(head@bit[1],head@bit[-1],grip,out['bow_m'])
    assert (grip-f['bow_m'].translation).length<1e-7
    assert out['pose'] is f['pose']
    return out

def fit(stage,frames,a,frozen):
    rows=[]
    for roll in (80.,90.,100.,110.,120.):
      for x,y in ((0.,0.),(-10.,0.),(10.,0.),(0.,-10.),(0.,10.),(-7.,-7.),(-7.,7.),(7.,-7.),(7.,7.)):
        f=tilt(stage,frames[0],roll,x,y);row=measure(stage,f,a)
        hits=sum(v for k,v in row.items() if k.endswith('_pairs') and k!='bow_visible_hands_pairs')
        row.update(roll_deg=roll,tilt_x_deg=x,tilt_y_deg=y,non_grip_hits=hits)
        rows.append(row)
        print('## R16 fit',roll,x,y,hits,round(row['string_to_calibrated_volar_patch_mm'],1),flush=True)
    safe=[r for r in rows if r['non_grip_hits']==0]
    safe.sort(key=lambda r:r['string_to_calibrated_volar_patch_mm'])
    (OUT/'fit.json').write_text(json.dumps({'rows':rows,'safe_by_distance':safe,'source_sha256':frozen},indent=2))

def proof(stage,frames,a,frozen,protected,materials):
    fitdata=json.loads((OUT/'fit.json').read_text());best=fitdata['safe_by_distance'][0]
    print('## R16 candidate',json.dumps(best),flush=True)
    corrected=[tilt(stage,f,best['roll_deg'],best['tilt_x_deg'],best['tilt_y_deg']) for f in frames]
    checks=[]
    for original,f in zip(frames,corrected):
        r14.apply(stage,original);current=anatomy(stage,original)
        checks.append({'phase':f['p'],**measure(stage,f,current)})
    print('## R16 full idle maxima',json.dumps({k:max(r[k] for r in checks) for k in checks[0] if k.endswith('_pairs')}),flush=True)
    base.rs.setup_render(base.CFG,24);base.rs.setup_lights(base.CFG,base.CFG['lighting']['preset']);bpy.context.scene.render.threads=2
    cam=base.hc.gk.ensure_camera('R16_Bow_Palmar_Review')
    target=(Vector(a['wrist'])+Vector(a['elbow'])+Vector(a['grip']))/3
    views={'top':(0,.12,-1),'left':(-1,0,-.25),'front_left':(-1,1,-.45)}
    for name,f in [('before',r14.adjust(stage,frames[0],-60)),('after',corrected[0])]:
        r14.apply(stage,f)
        for view,d in views.items():
            base.hc.gk.aim_camera(cam,stage.sc.rig.matrix_world@target,Vector(d),.86)
            base.hc.gk.render_png(cam,OUT/f'{name}_{view}.png',(800,800))
            print('## R16 proof',name,view,flush=True)
        base.hc.gk.aim_camera(cam,Vector((0,0,1.4)),Vector((-1,1,-.35)),3.9)
        base.hc.gk.render_png(cam,OUT/f'{name}_whole.png',(640,640))
    for o in [stage.kit['tack'],stage.kit['quiver'],stage.kit['bow'],stage.kit['bow_string'],base.warrior._STATE['source'],stage.sc.horse_mesh]:assert r12.fingerprint(o.data)==protected[o.name],o.name
    for m in base.warrior._STATE['source'].data.materials:assert r14.r6.material_signature(m)==materials[m.name],m.name
    for rel,expected in frozen.items():assert base.sha(base.REPO/rel)==expected,rel
    (OUT/'proof.json').write_text(json.dumps({'candidate':best,'anatomy':a,'checks':checks,'source_sha256':frozen,'protected_meshes':protected,'materials':materials,'arm_fingers_pose_objects_unchanged':True,'grip_center_unchanged':True,'scope':'Bow-only roll and small rigid tilt about unchanged grip; no arm edits.','author_review':'pending','installed':False},indent=2))

def main():
    mode=sys.argv[sys.argv.index('--')+1] if '--' in sys.argv else 'probe'
    OUT.mkdir(parents=True,exist_ok=True)
    stage,frames,frozen=r14.prepare()
    frozen[str(Path(__file__).relative_to(base.REPO))]=base.sha(Path(__file__))
    r14.apply(stage,frames[0]);a=anatomy(stage,frames[0]);print('## R16 anatomy',json.dumps(a),flush=True)
    protected={o.name:r12.fingerprint(o.data) for o in [stage.kit['tack'],stage.kit['quiver'],stage.kit['bow'],stage.kit['bow_string'],base.warrior._STATE['source'],stage.sc.horse_mesh]}
    materials={m.name:r14.r6.material_signature(m) for m in base.warrior._STATE['source'].data.materials}
    if mode=='fit':fit(stage,frames,a,frozen);return
    if mode=='proof':proof(stage,frames,a,frozen,protected,materials);return
    rolls={'previous':-60.,'minus90':-90.,'minus120':-120.,'minus150':-150.,'minus180':-180.,'minus240':-240.,'anatomical':a['roll_to_volar_sleeve_deg']}
    rows={}
    base.rs.setup_render(base.CFG,12);base.rs.setup_lights(base.CFG,base.CFG['lighting']['preset']);bpy.context.scene.render.threads=2
    cam=base.hc.gk.ensure_camera('R16_Bow_Forearm_Diagnostic')
    # Plan view exposes the bow plane relative to the forearm; torso close-up too.
    target=(Vector(a['wrist'])+Vector(a['elbow'])+Vector(a['grip']))/3
    views={'top':(0,.12,-1),'left':(-1,0,-.25),'front_left':(-1,1,-.45)}
    for name,deg in rolls.items():
        f=r14.adjust(stage,frames[0],deg)
        rows[name]={'roll_deg':deg,**measure(stage,f,a)}
        print('## R16 probe',name,json.dumps(rows[name]),flush=True)
        for view in (('top',) if mode=='probe' else views):
            base.hc.gk.aim_camera(cam,stage.sc.rig.matrix_world@target,Vector(views[view]),.86)
            base.hc.gk.render_png(cam,OUT/f'{name}_{view}.png',(640,640))
    for o in [stage.kit['tack'],stage.kit['quiver'],stage.kit['bow'],stage.kit['bow_string'],base.warrior._STATE['source'],stage.sc.horse_mesh]:assert r12.fingerprint(o.data)==protected[o.name],o.name
    for m in base.warrior._STATE['source'].data.materials:assert r14.r6.material_signature(m)==materials[m.name],m.name
    for rel,expected in frozen.items():assert base.sha(base.REPO/rel)==expected,rel
    (OUT/'probe.json').write_text(json.dumps({'anatomy':a,'angles':rows,'source_sha256':frozen,'protected_meshes':protected,'materials':materials,'author_review':'pending','installed':False},indent=2))

if __name__=='__main__':main()
