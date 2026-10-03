"""Disposable 30 Hz native cloth worker for changed head support travel."""
import bpy,sys,json,hashlib,math
from pathlib import Path
import numpy as np
HERE=Path(__file__).resolve().parent;UNIT=HERE.parents[1]
sys.path[:0]=[str(UNIT/'transition_cloth_r1'),str(UNIT/'finish_r1'),str(UNIT/'plume_motion_r3')]
from motion_common import Motion,b1,ac
import profiles,finish_common
pc=profiles.pc;sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
r=json.loads((HERE/'motion_receipt.json').read_text());assert sha(bpy.data.filepath)==r['candidate_sha256']
m=Motion();plume=bpy.data.objects[pc.PLUME];endpoints={};jobs={};hz=30
# Native goals belong to the authored sculpt, not an already sagged cached
# display shape. Re-initializing from that display caused a second 27-mm sag.
restbase=np.array([v.co[:] for v in plume.data.shape_keys.key_blocks[0].data])
for label in ('rest','ready','aim'):
    finish_common.pose(r,label,1);endpoints[label]=pc.evaluated(plume).copy()
# Strip render-only content before dense timeline extraction, retaining every
# actual collider's ancestors and all source rig actions in this disposable worker.
keep=set(pc.COLLIDERS)|{pc.PLUME,m.rig.name}
for name in tuple(keep):
    ancestor=bpy.data.objects[name].parent
    while ancestor is not None:
        keep.add(ancestor.name);ancestor=ancestor.parent
for obj in list(bpy.data.objects):
    if obj.name not in keep:bpy.data.objects.remove(obj,do_unlink=True)
plume.shape_key_clear()
for me in bpy.data.meshes:me.materials.clear()
for mat in list(bpy.data.materials):bpy.data.materials.remove(mat,do_unlink=True)
for im in list(bpy.data.images):bpy.data.images.remove(im,do_unlink=True)
def body_frame(pair,frame):
    ac.play(m.rig,bpy.data.actions[pair['body']])
    m.scene.frame_set(math.floor(frame),subframe=frame%1)
    bpy.context.view_layer.update()
for label in ('rest_to_ready','ready_to_rest','rest_to_aim','aim_to_rest'):
    pair=r['pairs'][label];length=round(pair['seconds']*hz);start=label.split('_to_')[0]
    # Warm from actual unchanged idle motion, rather than repeatedly cold-start
    # a single rigid pose. Aim is reached through the existing ready->aim join.
    prior=r['pairs']['rest' if start=='rest' else 'ready'];warm_length=round(prior['seconds']*hz)
    prefix=[1.]*45+[1+(prior['range'][1]-1)*i/warm_length for cycle in range(2) for i in range(warm_length+1)]
    poses=[]
    for frame in prefix:
        body_frame(prior,frame);poses.append(b1.capture(m.rig))
    if start=='aim':
        p=r['pairs']['ready_to_aim'];n=round(p['seconds']*hz)
        for i in range(n+1):
            body_frame(p,1+(p['range'][1]-1)*i/n);poses.append(b1.capture(m.rig))
    warmup=len(poses)
    for frame in [1+(pair['range'][1]-1)*i/length for i in range(length+1)]:
        body_frame(pair,frame);poses.append(b1.capture(m.rig))
    action=b1.write_action(m.ctx,'FS_RightFirst_Physics_'+label,list(range(1,len(poses)+1)),poses)
    jobs[label]={'action':action.name,'source_pair':pair,'total':len(poses),'extract_start':warmup,'hz':hz,'length':length+1,
                 'initialization':'45 static frames + two complete unchanged source idle cycles; aim through existing ready_to_aim.'}
    print('NATIVE TIMELINE PREPARED',label,len(poses),flush=True)
# Low/high use the same complete head motion, not merely matching endpoints.
head_identity={}
for label in ('rest_to_aim','aim_to_rest'):
    for variant in ('low','high'):
        alternate=label.replace('aim','aim_'+variant);worst=0.
        for frame in range(1,50):
            pair=r['pairs'][label];body_frame(pair,frame);mat=m.rig.matrix_world@m.rig.pose.bones['Head'].matrix
            pair=r['pairs'][alternate];body_frame(pair,frame);other=m.rig.matrix_world@m.rig.pose.bones['Head'].matrix
            worst=max(worst,max(abs(x-y) for aa,bb in zip(mat,other) for x,y in zip(aa,bb)))
        # Repeated pose baking introduces micrometre-scale float differences.
        # Bound those explicitly; don't describe them as bit-identical matrices.
        assert worst<1e-5,(alternate,'head differs materially',worst)
        head_identity[alternate]={'same_as':label,'maximum_world_matrix_difference':worst,'frames':49,
                                  'tolerance':1e-5,'meaning':'Same authored head path within saved-pose floating point precision.'}
for action in list(bpy.data.actions):
    if action.name not in {j['action'] for j in jobs.values()}:bpy.data.actions.remove(action,do_unlink=True)
m.scene.render.fps=hz;m.scene.render.fps_base=1.;out=HERE/'native';out.mkdir(exist_ok=True);clips={}
for label,job in jobs.items():
    start,end=label.split('_to_');base=restbase
    plume.data.vertices.foreach_set('co',base.astype(np.float32).ravel());plume.data.update()
    ac.play(m.rig,bpy.data.actions[job['action']]);m.scene.frame_set(1)
    print('SIMULATING RIGHT-FIRST PLUME',label,flush=True)
    original,sim,cloth,pins,settings,added,ground,collection=profiles.setup(m.scene,'springy_tip')
    states,world=pc.simulate(m.scene,sim,cloth,original,job['total'])
    raw=states[job['extract_start']:];display=raw.copy();full=pins['full_pins'];display[:,full]=base[full]
    n=len(raw);window=min(round(.35*hz),(n-1)//3)
    first=endpoints[start]-display[0];last=endpoints[end]-display[-1]
    for i in range(window+1):
        u=i/window;fade=1-u*u*u*(u*(u*6-15)+10)
        display[i]+=first*fade;display[-1-i]+=last*fade
    values={'max_displacement_mm':float(np.linalg.norm((raw-base)*70,axis=2).max()*1000),
            'max_step_mm':float(np.linalg.norm(np.diff(raw,axis=0)*70,axis=2).max()*1000),
            'max_root_drift_mm':float(np.linalg.norm((raw[:,full]-base[full])*70,axis=2).max()*1000),
            'max_display_adjustment_mm':float(np.linalg.norm((display-raw)*70,axis=2).max()*1000)}
    path=out/(label+'.npz')
    if path.exists():path.rename(out/(label+'_previous_'+sha(path)[:12]+'.npz'))
    np.savez_compressed(path,native=raw,display=display,base=base,proxy_native=pc.last_proxy_native[job['extract_start']:])
    clips[label]={**job,'file':str(path),'sha256':sha(path),'settings':settings,'root_vertices':full,**values,'endpoint_window_seconds':window/hz}
    (HERE/'cloth_receipt.json').write_text(json.dumps({'source':r['candidate'],'source_sha256':r['candidate_sha256'],'clips':clips,'complete':False,'head_identity':head_identity,
        'limitations':['Native proxy and mapped strand output retained separately from bounded quintic endpoint/root display fitting.','Low/high reuse identical head travel; fresh plume/arm clearance must also pass.','Disposable worker scene is not saved.']},indent=2)+'\n')
    pc.clear(sim,added,ground,collection)
    assert values['max_displacement_mm']<80 and values['max_step_mm']<40 and values['max_root_drift_mm']<2 and values['max_display_adjustment_mm']<25,(label,values)
    print('RIGHT-FIRST CLOTH COMPLETE',label,values,flush=True)
final=json.loads((HERE/'cloth_receipt.json').read_text());final['complete']=True
(HERE/'cloth_receipt.json').write_text(json.dumps(final,indent=2)+'\n')
