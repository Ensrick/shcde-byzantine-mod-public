"""Isolated feasibility probe: anatomical-region weight transfer onto Quaternius gait rig."""
import bpy
import json
import math
import sys
from collections import Counter
from pathlib import Path

from mathutils import Matrix, Vector
from mathutils.kdtree import KDTree

OUT = Path(__file__).resolve().parent / '_work'
sys.path.insert(0, str(Path('art/horse').resolve()))
import horse_common as hc

rig = bpy.data.objects['AnimalArmature']
target = bpy.data.objects['Horse']
rig.data.pose_position = 'REST'
bpy.context.scene.frame_set(0)
bpy.ops.wm.collada_import(filepath=str((OUT/'model/model.dae').resolve()))
src = bpy.data.objects['Horselowpoly']
src.name = 'Probe_Naminoff_Body'

# Match overall extrema, including hoof ground and nose, to the 1.5 m-withers gait rig.
# Collada's Y-up conversion sits in the imported object's 90-degree X rotation.
# Bake that matrix before doing anatomy tests or the hoof regions become wrong.
src.data.transform(src.matrix_world)
src.matrix_world = Matrix.Identity(4)
for v in src.data.vertices:
    v.co.x = 1.20*v.co.x
    v.co.y = 1.17*v.co.y - .29
    v.co.z = 1.12*v.co.z + .98
src.color = (.62, .34, .14, 1.0)
target.hide_render = True
for o in bpy.data.objects:
    if o.name.startswith('Horselowpoly'):
        o.hide_render = True
src.hide_render = False
rig.hide_render = True

gname = {g.index:g.name for g in target.vertex_groups}
tverts = list(target.data.vertices)
groups = []
for v in tverts:
    groups.append({gname[gw.group]: gw.weight for gw in v.groups})

def sum_prefix(w, prefixes, side=None):
    return sum(v for n,v in w.items() if n.startswith(prefixes) and (side is None or n.endswith(side)))

classifiers = {
    'fore.L': lambda w: sum_prefix(w, ('Front', 'IKFrontLeg', 'FF.'), '.L') > .12,
    'fore.R': lambda w: sum_prefix(w, ('Front', 'IKFrontLeg', 'FF.'), '.R') > .12,
    'hind.L': lambda w: sum_prefix(w, ('BackShoulder', 'BackLeg', 'BackUpperLeg', 'BackLowerLeg', 'IKBackLeg', 'FFB.'), '.L') > .12,
    'hind.R': lambda w: sum_prefix(w, ('BackShoulder', 'BackLeg', 'BackUpperLeg', 'BackLowerLeg', 'IKBackLeg', 'FFB.'), '.R') > .12,
    'head': lambda w: sum_prefix(w, ('Head', 'Neck', 'Ear')) > .12,
    'body': lambda w: sum_prefix(w, ('Body', 'Back', 'Torso', 'Neck')) > .12,
}

kds={}
for key,pred in classifiers.items():
    inds=[i for i,w in enumerate(groups) if pred(w)]
    kd=KDTree(len(inds))
    for i in inds:
        kd.insert(tverts[i].co,i)
    kd.balance()
    kds[key]=kd

def smooth(a,b,x):
    t=max(0,min(1,(x-a)/(b-a)))
    return t*t*(3-2*t)

def region_mix(p):
    """Continuous anatomical membership; avoid a cut at hip/shoulder seams."""
    side = 'L' if p.x >= 0 else 'R'
    lateral=smooth(.03,.11,abs(p.x))
    fore=smooth(-.22,-.48,p.y)*smooth(1.22,.95,p.z)*lateral
    hind=smooth(.10,.32,p.y)*smooth(1.39,1.08,p.z)*lateral
    head=smooth(-.68,-.94,p.y)*smooth(1.05,1.32,p.z)
    raw={'fore.'+side:fore,'hind.'+side:hind,'head':head}
    body=max(0.0,1.0-sum(raw.values()))
    raw['body']=body
    total=sum(raw.values())
    return {k:v/total for k,v in raw.items() if v>.0001}

def axial_limb_weights(key,z):
    """Continuous lengthwise weight profile, using the target rig's joint heights."""
    side=key.split('.')[1]
    if key.startswith('fore'):
        knots=[(-.02,{'FF':1}),(.06,{'FF':.65,'IKFrontLeg':.35}),
               (.13,{'IKFrontLeg':.8,'FrontLowerLeg':.2}),
               (.23,{'FrontLowerLeg':1}),(.40,{'FrontLowerLeg':1}),
               (.50,{'FrontLowerLeg':.45,'FrontUpperLeg':.55}),
               (.62,{'FrontUpperLeg':1}),(.82,{'FrontUpperLeg':1}),
               (.96,{'FrontUpperLeg':.55,'FrontShoulder':.45}),
               (1.08,{'FrontShoulder':.4,'Torso2':.6}),
               (1.24,{'Torso2':1})]
    else:
        knots=[(-.02,{'FFB':1}),(.06,{'FFB':.65,'IKBackLeg':.35}),
               (.13,{'IKBackLeg':.8,'BackLowerLeg':.2}),
               (.24,{'BackLowerLeg':1}),(.42,{'BackLowerLeg':1}),
               (.55,{'BackLowerLeg':.45,'BackUpperLeg':.55}),
               (.69,{'BackUpperLeg':1}),(.86,{'BackUpperLeg':.45,'BackLeg':.55}),
               (.98,{'BackLeg':1}),
               (1.13,{'BackLeg':.6,'BackShoulder':.4}),
               (1.27,{'BackShoulder':.6,'Back':.4}),
               (1.43,{'Back':1})]
    if z<=knots[0][0]: a,b,t=knots[0][1],knots[0][1],0
    elif z>=knots[-1][0]: a,b,t=knots[-1][1],knots[-1][1],0
    else:
        for (z0,a),(z1,b) in zip(knots,knots[1:]):
            if z0<=z<=z1:
                t=(z-z0)/(z1-z0)
                break
    names=set(a)|set(b)
    return {(n if n=='Torso2' or n=='Back' else n+'.'+side):
            (1-t)*a.get(n,0)+t*b.get(n,0) for n in names}

regions = Counter()
all_group_names=set()
for v in src.data.vertices:
    weights={}
    for key,portion in region_mix(v.co).items():
        regions[key]+=portion
        if key.startswith('fore.') or key.startswith('hind.'):
            for name,w in axial_limb_weights(key,v.co.z).items():
                weights[name]=weights.get(name,0.0)+portion*w
            continue
        near=kds[key].find_n(v.co,8)
        # Gaussian support smooths the 1,093-vertex donor over this denser model.
        norm=sum(math.exp(-(dist/.16)**2) for _,_,dist in near)
        for _,idx,dist in near:
            c=portion*math.exp(-(dist/.16)**2)/norm
            for name,w in groups[idx].items():
                weights[name]=weights.get(name,0.0)+c*w
    # Control bones are not needed for a mesh, and should never be donor weights.
    weights={n:w for n,w in weights.items() if w>.0001 and not n.startswith('PoleTarget')}
    s=sum(weights.values())
    for name,w in weights.items():
        all_group_names.add(name)
        src.vertex_groups.get(name) or src.vertex_groups.new(name=name)
        src.vertex_groups[name].add([v.index],w/s,'REPLACE')

arm=src.modifiers.new('CC0_Gait_Rig','ARMATURE')
arm.object=rig
rig.data.pose_position='POSE'

# Hoof contact subsets are fixed in the source rest state, one per limb.
hoof_ids={}
for key in ['fore.L','fore.R','hind.L','hind.R']:
    hoof_ids[key]=[v.index for v in src.data.vertices if key in region_mix(v.co) and
                   region_mix(v.co)[key]>.8 and v.co.z<.12]

def evaluated_points():
    dg=bpy.context.evaluated_depsgraph_get()
    e=src.evaluated_get(dg)
    m=e.to_mesh()
    pts=[e.matrix_world@v.co for v in m.vertices]
    e.to_mesh_clear()
    return pts

def frame_metrics(action,frame):
    hc.play(rig,bpy.data.actions[action])
    bpy.context.scene.frame_set(frame)
    pts=evaluated_points()
    legs={}
    for key,inds in hoof_ids.items():
        vs=[pts[i] for i in inds]
        legs[key]=dict(bottom=round(min(p.z for p in vs),4),
                       center=[round(sum(p[j] for p in vs)/len(vs),4) for j in range(3)])
    # Measuring deformation in the body's own topology catches collapses hidden by silhouette.
    edges=[]
    for edge in src.data.edges:
        a,b=edge.vertices
        v0,v1=src.data.vertices[a].co,src.data.vertices[b].co
        rest=(v0-v1).length
        now=(pts[a]-pts[b]).length
        if rest>1e-5:
            edges.append((now/rest,a,b))
    edges.sort(key=lambda item:item[0])
    extreme=[]
    if frame in (8,16):
        for ratio,a,b in edges[-8:]:
            extreme.append(dict(ratio=round(ratio,2),
                                rest_a=[round(x,3) for x in src.data.vertices[a].co],
                                rest_b=[round(x,3) for x in src.data.vertices[b].co],
                                now_a=[round(x,3) for x in pts[a]],
                                now_b=[round(x,3) for x in pts[b]]))
    return dict(hooves=legs, edge_ratio=dict(p01=round(edges[int(.01*(len(edges)-1))][0],3),
                                             p99=round(edges[int(.99*(len(edges)-1))][0],3),
                                             max=round(edges[-1][0],3)),
                extreme_edges=extreme,
                bbox_z=[round(min(p.z for p in pts),3),round(max(p.z for p in pts),3)])

reports={}
for action,frames in [('Horse_Walk',list(range(0,32,2))),
                      ('Horse_Canter',list(range(0,32,2))),
                      ('Horse_Gallop',list(range(0,32,2))),
                      ('Horse_Idle_Phases',list(range(1,33,2)))]:
    reports[action]={str(f):frame_metrics(action,f) for f in frames}
    print('METRIC',action,len(frames))

# Review stills at actual representative gait phases. Never save into production art.
scene=bpy.context.scene
scene.render.engine='BLENDER_WORKBENCH'
scene.display.shading.light='STUDIO'
scene.display.shading.color_type='OBJECT'
scene.display.shading.show_shadows=True
scene.display.shading.show_cavity=True
scene.display.shading.cavity_type='BOTH'
scene.render.image_settings.file_format='PNG'
scene.render.resolution_x=480
scene.render.resolution_y=390
scene.render.resolution_percentage=100
cam_data=bpy.data.cameras.new('ProbeCam')
cam=bpy.data.objects.new('ProbeCam',cam_data)
scene.collection.objects.link(cam)
scene.camera=cam
cam_data.type='ORTHO'
cam_data.ortho_scale=3.1
at=Vector((0,-.25,1.0))
cam.location=at+Vector((2.7,-4.3,1.8))
cam.rotation_euler=(at-cam.location).to_track_quat('-Z','Y').to_euler()

for action,frames in [('Horse_Walk',[0,4,8,12,16,20,24,28]),
                      ('Horse_Canter',[0,4,8,12,16,20,24,28])]:
    for f in frames:
        hc.play(rig,bpy.data.actions[action])
        scene.frame_set(f)
        scene.render.filepath=str((OUT/f'{action}_{f:02d}.png').resolve())
        bpy.ops.render.render(write_still=True)
        print('RENDER',action,f)

result=dict(method='semantic region restricted nearest-8 donor vertex weights',
            regions=dict(regions), source_verts=len(src.data.vertices),
            target_verts=len(target.data.vertices), group_count=len(all_group_names),
            hoof_indices={k:len(v) for k,v in hoof_ids.items()},frames=reports)
(OUT/'semantic_bind_metrics.json').write_text(json.dumps(result,indent=2),encoding='utf-8')
bpy.ops.wm.save_as_mainfile(filepath=str((OUT/'semantic_bind_probe.blend').resolve()))
print('SAVED_PROBE')
