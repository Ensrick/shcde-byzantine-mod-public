"""Bounded R55 correction: +10% arrows and a grounded, settling dropped spear."""
import sys,json,math
from pathlib import Path
import bpy,numpy as np
from mathutils import Vector,Matrix,Quaternion
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import arrow_death_r55 as prev
d=prev.d;base=prev.base
OUT=base.ART/'border_rider/review/arrow_size_spear_settle_r56'
SOURCE=prev.CANDIDATE
CANDIDATE=OUT/'_work/Border_Rider_Arrow_Death_Settled_Spear_R56_DRAFT.blend'

def select(ordinary=False):
    global OUT,SOURCE,CANDIDATE
    if ordinary:
        OUT=base.ART/'border_rider/review/death_spear_settle_r56'
        SOURCE=prev.SOURCE
        CANDIDATE=OUT/'_work/Border_Rider_Ordinary_Death_Settled_Spear_R56_DRAFT.blend'

def inspect():
    OUT.mkdir(parents=True,exist_ok=True)
    obj=bpy.data.objects['BR_Spear']
    v=np.array([list(v.co) for v in obj.data.vertices]);center=v.mean(axis=0)
    axis=np.linalg.svd(v-center,full_matrices=False)[2][0]
    ends=[center+axis*np.dot(v-center,axis).min(),center+axis*np.dot(v-center,axis).max()]
    poses=[]
    for f in (15,25,35,45,49,55,60,65,73,113):
        d.frame(f)
        vertices,_=base.hc.ac.world_mesh(obj)
        poses.append(dict(frame=f,matrix=list(map(list,obj.matrix_world)),ends=[list(obj.matrix_world@Vector(e)) for e in ends],
                          minimum=vertices.min(axis=0).tolist(),maximum=vertices.max(axis=0).tolist()))
    (OUT/'intake.json').write_text(json.dumps(dict(source=str(SOURCE),source_sha256=base.sha(SOURCE),axis=axis.tolist(),center=center.tolist(),poses=poses),indent=2),encoding='utf-8')
    print('## spear endpoints',json.dumps(poses),flush=True)

def settle_spear():
    obj=bpy.data.objects['BR_Spear'];action=obj.animation_data.action
    vertices=np.array([list(v.co) for v in obj.data.vertices]);mean=vertices.mean(axis=0)
    axis=np.linalg.svd(vertices-mean,full_matrices=False)[2][0]
    extents=np.dot(vertices-mean,axis)
    center=Vector(mean+axis*(extents.min()+extents.max())/2)
    d.frame(34);oldcenter=obj.matrix_world@center
    d.frame(35);startcenter=obj.matrix_world@center;q0=obj.matrix_world.to_quaternion();scale=obj.matrix_world.to_scale()
    downward=min(-.1,(startcenter.z-oldcenter.z)*d.FPS)
    worldaxis=q0@Vector(axis);horizontal=Vector((worldaxis.x,worldaxis.y,0)).normalized()
    qflat=worldaxis.rotation_difference(horizontal)@q0
    # Let the wide spearhead lie on its flat rather than remain balanced on edge.
    candidates=[qflat@Quaternion(Vector(axis),math.radians(a)) for a in range(-180,181,5)]
    def height_span(q):
        zs=[(q@Vector(v)).z for v in vertices]
        return max(zs)-min(zs)
    qflat=min(candidates,key=height_span)
    values={};contact=None
    for k in range(4*(d.END-35)+1):
        f=35+k/4;t=(f-35)/d.FPS
        q=q0 if contact is None else q0.slerp(qflat,d.prev.eased((f-contact)/7))
        # Continue gravity to actual mesh contact, then a small damped rebound.
        displacement=Vector((-.18*d.prev.eased((f-35)/20),-.015*d.prev.eased((f-35)/20),0))
        midpoint=startcenter+displacement
        relative=Matrix.LocRotScale(Vector(),q,scale)
        offsets=np.array([list(relative@(Vector(v)-center)) for v in vertices])
        resting_z=base.hc.GROUND_Z+.003-float(offsets[:,2].min())
        falling_z=startcenter.z+downward*t-4.905*t*t
        if contact is None and falling_z<=resting_z:contact=f
        if contact is None:midpoint.z=falling_z
        else:
            age=(f-contact)/d.FPS
            rebound=.028*math.exp(-12*age)*abs(math.sin(28*age)) if f<60 else 0
            midpoint.z=resting_z+rebound
        location=midpoint-(relative@center)
        d.put(values,'location',location,f);d.put(values,'rotation_quaternion',q,f)
    replacements={}
    for c in d.prev.action_curves(action):
        if c.data_path not in ('location','rotation_quaternion'):continue
        key=(c.data_path,c.array_index)
        earlier=[v for p in c.keyframe_points if p.co.x<35 for v in p.co]
        replacements[key]=earlier+values[key]
    base.hc.ac.replace_keys(action,replacements)
    # Preserve the original constant grip handoff at frame 14.
    for c in d.prev.action_curves(action):
        if c.data_path=='location':
            for p in c.keyframe_points:
                if p.co.x==d.RELEASE:p.interpolation='CONSTANT'
    return dict(start_frame=35,first_ground_contact_frame=contact,fully_settled_frame=60,
        method='Continued measured downward velocity/gravity to evaluated mesh contact; level shaft and spearhead resting on its flat; small damped rebound; static final pose',
        local_axis=axis.tolist(),local_center=list(center),downward_velocity_m_s=downward)

def build(ordinary=False):
    select(ordinary);OUT.mkdir(parents=True,exist_ok=True);(OUT/'_work').mkdir(exist_ok=True)
    original=json.loads((SOURCE.parents[1]/'build_receipt.json').read_text())
    assert Path(bpy.data.filepath).resolve()==SOURCE.resolve()
    assert base.sha(SOURCE)==original['candidate_sha256']
    excluded=[] if ordinary else [a['arrow'] for a in original['anchors']]
    meshes={o.name:d.prev.team_cloth_r29.geometry_digest(o) for o in bpy.data.objects if o.type=='MESH' and o.name not in excluded}
    materials={m.name:d.prev.idle_padded_r6.material_signature(m) for m in bpy.data.materials if m.node_tree}
    plain={m.name:dict(color=list(m.diffuse_color),metallic=m.metallic,roughness=m.roughness,use_nodes=m.use_nodes) for m in bpy.data.materials if not m.node_tree}
    spear_action=bpy.data.objects['BR_Spear'].animation_data.action.name
    actions={a.name:prev.action_digest(a) for a in bpy.data.actions if a.name!=spear_action}
    arrows={}
    for name in excluded:
        obj=bpy.data.objects[name];arrows[name]=[list(v.co) for v in obj.data.vertices]
        for v in obj.data.vertices:v.co*=1.1
        obj.data.update()
    settling=settle_spear()
    d.frame(1);bpy.ops.wm.save_as_mainfile(filepath=str(CANDIDATE),compress=True)
    receipt=dict(original);receipt.update(source=str(SOURCE),source_sha256=base.sha(SOURCE),candidate=str(CANDIDATE),candidate_sha256=base.sha(CANDIDATE),
        ordinary=ordinary,meshes=meshes,materials=materials,plain_materials=plain,original_actions=actions,
        source_arrow_vertices=arrows,arrow_scale_factor=1.1 if arrows else None,spear_settling=settling,
        corrected_spear_action=prev.action_digest(bpy.data.objects['BR_Spear'].animation_data.action),
        author_review='R56 corrected spear and enlarged arrows pending',installed=False)
    if arrows:receipt['arrow_dimensions_m']={n:v*1.1 for n,v in original['arrow_dimensions_m'].items()}
    (OUT/'build_receipt.json').write_text(json.dumps(receipt,indent=2),encoding='utf-8')
    print('## R56', 'ordinary' if ordinary else 'arrow', 'death saved; spear contact',settling['first_ground_contact_frame'],flush=True)

def check(ordinary=False):
    select(ordinary);receipt=json.loads((OUT/'build_receipt.json').read_text())
    if 'corrected_spear_action' in receipt:
        assert prev.action_digest(bpy.data.objects['BR_Spear'].animation_data.action)==receipt['corrected_spear_action'],'Loaded spear action differs from saved correction receipt'
    if ordinary:
        d.OUT=OUT;d.check()
        assert all(prev.action_digest(bpy.data.actions[n])==h for n,h in receipt['original_actions'].items())
        for n,e in receipt['plain_materials'].items():
            m=bpy.data.materials[n];assert dict(color=list(m.diffuse_color),metallic=m.metallic,roughness=m.roughness,use_nodes=m.use_nodes)==e
    else:
        prev.OUT=OUT;prev.check()
        for n,verts in receipt['source_arrow_vertices'].items():
            actual=np.array([list(v.co) for v in bpy.data.objects[n].data.vertices])
            assert np.max(np.abs(actual-np.array(verts)*1.1))<1e-6,n
    obj=bpy.data.objects['BR_Spear'];axis=Vector(receipt['spear_settling']['local_axis'])
    maximum_z=-100;maximum_axis_z=0;held=None
    for k in range(4*(d.END-60)+1):
        f=60+k/4;d.frame(f);verts,_=base.hc.ac.world_mesh(obj)
        low=float(verts[:,2].min());high=float(verts[:,2].max())
        assert base.hc.GROUND_Z+.002<=low<=base.hc.GROUND_Z+.004,(f,'spear ground support',low)
        assert high<base.hc.GROUND_Z+.075,(f,'spear still raised',high)
        maximum_z=max(maximum_z,high);z=abs((obj.matrix_world.to_3x3()@axis).normalized().z);maximum_axis_z=max(maximum_axis_z,z)
        assert z<1e-5,(f,'shaft not level',z)
        if held is None:held=np.array(obj.matrix_world)
        else:assert np.max(np.abs(np.array(obj.matrix_world)-held))<1e-6,(f,'spear not settled')
    result=json.loads((OUT/'saved_checks.json').read_text())
    result.update(spear_settled_checks=dict(samples=213,frames=[60,113],maximum_mesh_z_m=maximum_z,maximum_shaft_vertical_component=maximum_axis_z,final_pose_held=True),
                  protected_actions=len(receipt['original_actions']),arrow_scale_factor=receipt['arrow_scale_factor'],candidate_sha256=receipt['candidate_sha256'])
    (OUT/'saved_checks.json').write_text(json.dumps(result,indent=2),encoding='utf-8')
    # Seal older local build receipts only after the complete numerical audit.
    receipt['corrected_spear_action']=prev.action_digest(obj.animation_data.action)
    (OUT/'build_receipt.json').write_text(json.dumps(receipt,indent=2),encoding='utf-8')
    print('## R56 saved settled-spear and preservation checks passed',flush=True)

def reviewed_input(ordinary):
    select(ordinary);receipt=json.loads((OUT/'build_receipt.json').read_text());checks=json.loads((OUT/'saved_checks.json').read_text())
    assert checks.get('candidate_sha256')==receipt['candidate_sha256'] and checks.get('spear_settled_checks',{}).get('final_pose_held'), 'Require the complete settled-spear audit of this exact candidate'
    d.OUT=OUT
def proof(ordinary=False):reviewed_input(ordinary);d.proof()
def render(ordinary=False):reviewed_input(ordinary);d.render()

if __name__=='__main__':
    mode=sys.argv[sys.argv.index('--')+1] if '--' in sys.argv else 'inspect'
    ordinary=mode.startswith('ordinary_')
    if mode=='inspect':inspect()
    else:{'build':build,'check':check,'proof':proof,'render':render}[mode.removeprefix('ordinary_')](ordinary)
