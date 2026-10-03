"""Right back first: whole support shift with immutable R2 forward upper-body motion."""
import bpy,sys,json,math,hashlib,ast
from pathlib import Path
from mathutils import Matrix,Vector
HERE=Path(__file__).resolve().parent;UNIT=HERE.parents[1]
sys.path[:0]=[str(UNIT/'transition_cloth_r1'),str(UNIT/'finish_r1')]
from motion_common import Motion,b1,cc,ac,ec,smooth
import finish_common,preserve
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
r=json.loads((HERE.parent/'r2/receipt.json').read_text());assert sha(bpy.data.filepath)==r['candidate_sha256']
protected=preserve.manifest();m=Motion();pairs=dict(r['pairs']);reports={}
# Only definitions, never execute the previous builder's top-level edits.
tree=ast.parse((HERE.parent/'r2/build.py').read_text())
exec(compile(ast.Module(body=[n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name in ('plane_frame','endpoint','fit_leg')],type_ignores=[]),'leg_frame_helpers','exec'))

def translate_body(body,delta):
    local=b1.parent_frame(m.rig,'pelvis').to_3x3().inverted()@(m.rig.matrix_world.inverted().to_3x3()@delta)
    body['pelvis']=(body['pelvis'][0],body['pelvis'][1]+local)
    b1.apply_pose(m.ctx,body)

def hip_center():
    return sum((m.rig.matrix_world@m.rig.pose.bones['thigh_'+s].head for s in 'lr'),Vector())*.5

for finish in ('ready','aim','aim_low','aim_high'):
    a=endpoint('rest');ha=hip_center();b=endpoint(finish);hb=hip_center()
    oa=ha-(a['feet']['l']['point']+a['feet']['r']['point'])*.5
    ob=hb-(b['feet']['l']['point']+b['feet']['r']['point'])*.5
    label='rest_to_'+finish;spec=r['pairs'][label];count=spec['range'][1]
    poses=[];mounts=[];rows=[]
    for i in range(count):
        t=i/(count-1);finish_common.pose(r,label,i+1)
        original=b1.capture(m.rig);body=b1.capture(m.rig);world=m.prop.matrix_world.copy()
        feet={};progresses={};shift=Vector();lower=0.;errors={}
        for s,window in [('r',(.06,.50)),('l',(.50,.94))]:
            p=smooth((t-window[0])/(window[1]-window[0]));progresses[s]=p
            target=a['feet'][s]['point'].lerp(b['feet'][s]['point'],p)
            if window[0]<t<window[1]:target.z+=.045*math.sin(math.pi*(t-window[0])/(window[1]-window[0]))**2
            feet[s]=target
        if i not in (0,count-1):
            # Pelvis follows the actual new support midpoint. Upper-body
            # rotations are preserved, and its device receives the same shift.
            hip=hip_center();goal=(feet['l']+feet['r'])*.5+oa.lerp(ob,smooth(t))
            # Don't center the whole body over a foot which is still swinging.
            # Retain some source support over the planted front foot. Full
            # midpoint centering caused an excessive backward body excursion
            # and a failed plume join; real leg reach is still checked below.
            shift=Vector((goal.x-hip.x,.65*(goal.y-hip.y),0))
            # Brief shift onto the planted foot; no arbitrary single-limb edit.
            if .06<t<.50:shift.x+=.012*math.sin(math.pi*(t-.06)/.44)
            elif .50<t<.94:shift.x-=.012*math.sin(math.pi*(t-.50)/.44)
            translate_body(body,shift)
            for s in 'lr':
                th,ca,fo=[m.rig.pose.bones[n+'_'+s] for n in ('thigh','calf','foot')]
                root=m.rig.matrix_world@th.head
                length=(ca.head-th.head).length+(fo.head-ca.head).length-.0005
                xy=(root-feet[s]).xy.length;assert xy<length,('horizontal reach',label,i,s)
                lower=max(lower,root.z-feet[s].z-math.sqrt(length*length-xy*xy))
            assert lower<.03,('support lowering exceeds existing bound',label,i,lower)
            if lower>0:
                translate_body(body,Vector((0,0,-lower)));shift.z-=lower
            for s in 'lr':
                error=fit_leg(a,b,s,feet[s],progresses[s]);errors[s]=error*1000
                assert error<.0005,(label,i,s,error)
            world.translation+=shift;m.prop.animation_data_clear();m.prop.matrix_world=world
            bpy.context.view_layer.update()
        fitted=b1.capture(m.rig)
        legs={n+'_'+s for s in 'lr' for n in ('thigh','calf','foot')}
        assert all(fitted[n]==original[n] for n in original if n not in legs|{'pelvis'}),('upper body changed',label,i)
        grips=cc.measurements(m.rig,m.prop)
        assert max(v['grip_error_mm'] for v in grips.values())<.05,(label,i,grips)
        poses.append(fitted);mounts.append(m.prop.matrix_basis.copy())
        rows.append({'frame':i+1,'right_step':progresses['r'],'left_step':progresses['l'],
                     'feet':{s:list(m.rig.matrix_world@m.rig.pose.bones['foot_'+s].head) for s in 'lr'},
                     'support_shift':list(shift),'extra_lowering_m':lower,'ankle_errors_mm':errors,
                     'soles':{s:b1.sole_min(m.ctx,s) for s in 'lr'},'grips':grips})
    pair=m.write('FS_Firing_RightFirst_'+label.title()+'_R3',poses,mounts,spec['fps'])
    pair['plume']=spec['plume'];pair['plume_status']='Temporary source track pending new native bake.'
    pairs[label]=pair;reports[label]=rows
    reverse=finish+'_to_rest';spec=r['pairs'][reverse]
    pair=m.write('FS_Firing_RightFirst_'+reverse.title()+'_R3',list(reversed(poses)),list(reversed(mounts)),spec['fps'])
    pair['plume']=spec['plume'];pair['plume_status']='Temporary source track pending new native bake.'
    pairs[reverse]=pair
    print('RIGHT-FIRST COMPLETE JOIN',label,'max lower',max(x['extra_lowering_m'] for x in rows),flush=True)
preserved=preserve.check(protected);finish_common.pose({'pairs':pairs},'rest',1)
path=HERE/'motion_r3.blend';bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(path),compress=True)
out={**r,'source':r['candidate'],'source_sha256':r['candidate_sha256'],'candidate':str(path),'candidate_sha256':sha(path),
     'pairs':pairs,'preserved':preserved,'reports':reports,'changed_actions':list(reports)+[x.replace('rest_to_','')+'_to_rest' for x in reports],
     'author_review':'pending','installed':False,'scope':'Right foot back, then left forward; paired pelvis/device support shift; R2 aim angles preserved.',
     'plume_limits':'Motion-only provisional artifact; head translation changed, so source plume is not certified.'}
(HERE/'motion_receipt.json').write_text(json.dumps(out,indent=2)+'\n')
print('MOTION SAVED',sha(path),flush=True)
