"""Arrow death layered onto the author-approved R54 fall. Native preview only."""
import sys, json, math
from pathlib import Path
import bpy, bmesh, numpy as np
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import death_r54 as d
base = d.base
OUT = base.ART / 'border_rider/review/arrow_death_r55'
SOURCE = base.ART / 'border_rider/review/death_r54/_work/Border_Rider_Ragdoll_Death_R54_DRAFT.blend'
CANDIDATE = OUT / '_work/Border_Rider_Arrow_Death_R55_DRAFT.blend'

def surface(name, origin, direction):
    vertices, triangles = base.hc.ac.world_mesh(bpy.data.objects[name])
    hit, normal, tri, distance = BVHTree.FromPolygons(vertices, triangles, all_triangles=True).ray_cast(Vector(origin), Vector(direction), 5)
    assert hit is not None, (name, origin, direction)
    ids = triangles[tri]
    a, b, c = (Vector(vertices[i]) for i in ids)
    uv = np.linalg.lstsq(np.column_stack((np.array(b-a), np.array(c-a))), np.array(hit-a), rcond=None)[0]
    weights = [1-float(uv.sum()), float(uv[0]), float(uv[1])]
    return dict(object=name, ids=[int(i) for i in ids], weights=weights, hit=list(hit), normal=list(normal))

def position(anchor):
    vertices, _ = base.hc.ac.world_mesh(bpy.data.objects[anchor['object']])
    a,b,c = (Vector(vertices[i]) for i in anchor['ids'])
    p = sum((v*w for v,w in zip((a,b,c), anchor['weights'])), Vector())
    n = (b-a).cross(c-a).normalized()
    x = (b-a).normalized()
    y = n.cross(x).normalized()
    return p, Matrix((x,y,n)).transposed()

def inspect():
    OUT.mkdir(parents=True, exist_ok=True)
    d.frame(1)
    rig=bpy.data.objects[base.br.RIG]
    horse=bpy.data.objects['AnimalArmature']
    print('## rider bones', [(n,list(rig.matrix_world@rig.pose.bones[n].head)) for n in ['spine_02','spine_03','neck_01']], flush=True)
    print('## horse bones', [(n,list(horse.matrix_world@horse.pose.bones[n].head)) for n in ['Torso','Torso2','Torso3']], flush=True)
    for name in [base.cat_horse.BODY, 'Warrior_Part_Upper_R44_Live']:
        v,_=base.hc.ac.world_mesh(bpy.data.objects[name])
        print('## bounds', name,v.min(axis=0).tolist(),v.max(axis=0).tolist(), flush=True)
    probes=[]
    for y in [-.6,-.4,-.2]:
        try: probes.append(surface(base.cat_horse.BODY,(-2,y,1.15),(1,0,0)))
        except AssertionError: pass
    for z in [1.7,1.8,1.9,2.0]:
        try: probes.append(surface('Warrior_Part_Upper_R44_Live',(-.075,-2,z),(0,1,0)))
        except AssertionError: pass
    for a in probes:
        d.frame(1); p,t=position(a); a['frame1']=dict(point=list(p), normal=list(t.col[2]))
        d.frame(73); p,t=position(a); a['frame73']=dict(point=list(p), normal=list(t.col[2]))
    (OUT/'intake.json').write_text(json.dumps(probes,indent=2),encoding='utf-8')
    print('## probes', json.dumps(probes),flush=True)

def action_digest(action):
    import hashlib
    payload=[(c.data_path,c.array_index,[(list(k.co),k.interpolation,list(k.handle_left),list(k.handle_right)) for k in c.keyframe_points]) for c in d.prev.action_curves(action)]
    return hashlib.sha256(json.dumps(payload,sort_keys=True).encode()).hexdigest()

def material(name, color, metallic=0, roughness=.8):
    m=bpy.data.materials.new(name);m.use_nodes=True
    p=m.node_tree.nodes.get('Principled BSDF')
    p.inputs['Base Color'].default_value=(*color,1)
    p.inputs['Metallic'].default_value=metallic;p.inputs['Roughness'].default_value=roughness
    return m

def arrow(name, materials):
    # Origin is the measured skin entry. +Z points outward to the nock.
    bm=bmesh.new()
    base.br.add_tube(bm,[(0,0,-.035),(0,0,.535)],.006,8,0)
    tip=bm.verts.new((0,0,-.085))
    ring=[bm.verts.new(v) for v in [(-.012,0,-.035),(0,.004,-.035),(.012,0,-.035),(0,-.004,-.035)]]
    for i in range(4):bm.faces.new((tip,ring[i],ring[(i+1)%4])).material_index=1
    for i in range(3):
        a=2*math.pi*i/3
        outline=[(.006,.420),(.023,.440),(.027,.500),(.009,.525)]
        verts=[bm.verts.new((r*math.cos(a),r*math.sin(a),z)) for r,z in outline]
        bm.faces.new(verts).material_index=2
    mesh=bpy.data.meshes.new(name);bm.to_mesh(mesh);bm.free()
    obj=bpy.data.objects.new(name,mesh);bpy.context.collection.objects.link(obj)
    for m in materials:mesh.materials.append(m)
    obj.rotation_mode='QUATERNION'
    obj['purpose']='Embedded arrow; measured skin triangle attachment; original fall untouched'
    return obj

def blood_pool(center):
    verts=[(0,0,0)];count=48
    for i in range(count):
        a=2*math.pi*i/count;r=1+.065*math.sin(3*a)+.045*math.sin(7*a)
        verts.append((.46*r*math.cos(a),.34*r*math.sin(a),0))
    mesh=bpy.data.meshes.new('BR_R55_Horse_Blood');mesh.from_pydata(verts,[],[(0,i+1,(i+1)%count+1) for i in range(count)])
    obj=bpy.data.objects.new('BR_R55_Horse_Blood',mesh);bpy.context.collection.objects.link(obj)
    mesh.materials.append(bpy.data.materials['BR_R54_Blood'])
    obj.location=(center.x,center.y,base.hc.GROUND_Z+.002)
    keys={}
    for f in range(1,d.END+1):d.put(keys,'scale',[max(.001,d.prev.eased((f-60)/13))]*3,f)
    base.hc.ac.write_keys('BR_R55_Horse_Blood_Growth',obj,keys)
    return obj

def build():
    OUT.mkdir(parents=True,exist_ok=True);(OUT/'_work').mkdir(exist_ok=True)
    original=json.loads((base.ART/'border_rider/review/death_r54/build_receipt.json').read_text())
    assert Path(bpy.data.filepath).resolve()==SOURCE.resolve()
    assert base.sha(SOURCE)==original['candidate_sha256']
    meshes={o.name:d.prev.team_cloth_r29.geometry_digest(o) for o in bpy.data.objects if o.type=='MESH'}
    materials={m.name:d.prev.idle_padded_r6.material_signature(m) for m in bpy.data.materials if m.node_tree}
    plain_materials={m.name:dict(color=list(m.diffuse_color),metallic=m.metallic,roughness=m.roughness,use_nodes=m.use_nodes) for m in bpy.data.materials if not m.node_tree}
    actions={a.name:action_digest(a) for a in bpy.data.actions}
    d.frame(1)
    anchors=[surface(base.cat_horse.BODY,(-2,-.6,1.15),(1,0,0)),surface('Warrior_Part_Upper_R44_Live',(-.075,-2,1.9),(0,1,0))]
    arrows=[]
    newmaterials=[material('BR_R55_Arrow_Wood',(.34,.19,.07)),material('BR_R55_Arrow_Steel',(.32,.37,.40),.85,.25),material('BR_R55_Arrow_Feathers',(.72,.70,.61))]
    for label,anchor in zip(('Horse_Front_Flank','Rider_Chest'),anchors):
        p,t=position(anchor)
        outward=(t.col[2]+Vector((0,-.55,.12)) if label.startswith('Horse') else t.col[2]).normalized()
        anchor['outward_in_triangle_frame']=list(t.inverted()@outward)
        obj=arrow('BR_R55_Arrow_'+label,newmaterials);anchor['arrow']=obj.name
        arrows.append(obj)
    keys=[{} for _ in arrows];last=[None]*2
    for k in range(4*(d.END-1)+1):
        f=1+k/4;d.frame(f)
        for i,(obj,anchor) in enumerate(zip(arrows,anchors)):
            p,t=position(anchor);outward=t@Vector(anchor['outward_in_triangle_frame'])
            q=outward.to_track_quat('Z','Y')
            if last[i] is not None and q.dot(last[i])<0:q.negate()
            last[i]=q.copy()
            d.put(keys[i],'location',p,f);d.put(keys[i],'rotation_quaternion',q,f)
    for obj,key in zip(arrows,keys):base.hc.ac.write_keys(obj.name+'_Embedded',obj,key)
    d.frame(d.FALL_END)
    horsecenter,_=position(anchors[0]);pool=blood_pool(horsecenter)
    d.frame(1)
    assert all(action_digest(bpy.data.actions[n])==h for n,h in actions.items())
    bpy.ops.wm.save_as_mainfile(filepath=str(CANDIDATE),compress=True)
    receipt=dict(original)
    receipt.update(source=str(SOURCE),source_sha256=base.sha(SOURCE),candidate=str(CANDIDATE),candidate_sha256=base.sha(CANDIDATE),
        meshes=meshes,materials=materials,plain_materials=plain_materials,original_actions=actions,anchors=anchors,horse_pool=pool.name,
        author_review='R55 pending; source R54 shown fall approved by author: Wow, nailed it!',installed=False,
        arrow_dimensions_m=dict(total_length=.620,exposed_length=.535,shaft_diameter=.012,maximum_fletching_width=.054),
        limitations=['Begins immediately after impact with both arrows embedded; no incoming projectile or runtime damage routing.',
                      'Original approved R54 fall and its documented limitations unchanged.',
                      'Review only; no sprites exported or installed.'])
    (OUT/'build_receipt.json').write_text(json.dumps(receipt,indent=2),encoding='utf-8')
    print('## R55 arrow variant saved; accepted fall actions untouched',flush=True)

def check():
    d.OUT=OUT
    d.check()
    receipt=json.loads((OUT/'build_receipt.json').read_text())
    for name,expected in receipt['plain_materials'].items():
        m=bpy.data.materials[name]
        assert dict(color=list(m.diffuse_color),metallic=m.metallic,roughness=m.roughness,use_nodes=m.use_nodes)==expected,name
    assert all(action_digest(bpy.data.actions[n])==h for n,h in receipt['original_actions'].items()),'Approved fall action changed'
    maximum_anchor_error=0;minimum_exposed_arrow_z=100;maximum_angle_error=0
    for k in range(4*(d.END-1)+1):
        f=1+k/4;d.frame(f)
        for anchor in receipt['anchors']:
            obj=bpy.data.objects[anchor['arrow']];p,t=position(anchor)
            error=(obj.matrix_world.translation-p).length;maximum_anchor_error=max(maximum_anchor_error,error)
            assert error<1e-5,(f,obj.name,'skin anchor',error)
            expected=(t@Vector(anchor['outward_in_triangle_frame'])).normalized()
            angle=obj.matrix_world.to_3x3().col[2].normalized().angle(expected)
            maximum_angle_error=max(maximum_angle_error,angle)
            assert angle<.002,(f,obj.name,'arrow axis',angle)
            verts,_=base.hc.ac.world_mesh(obj)
            exposed=[v[2] for local,v in zip(obj.data.vertices,verts) if local.co.z>=0]
            low=float(min(exposed));minimum_exposed_arrow_z=min(low,minimum_exposed_arrow_z)
            assert low>=base.hc.GROUND_Z-.002,(f,obj.name,'exposed arrow below ground',low)
        if f>=d.FALL_END:
            for name in ('BR_R54_Ground_Blood',receipt['horse_pool']):
                assert (bpy.data.objects[name].scale-Vector((1,1,1))).length<1e-6,(f,name,'pool not at final size')
    result=json.loads((OUT/'saved_checks.json').read_text())
    result.update(arrow_samples=449,maximum_anchor_error_m=maximum_anchor_error,maximum_arrow_angle_error_radians=maximum_angle_error,
        minimum_exposed_arrow_z=minimum_exposed_arrow_z,approved_fall_actions_preserved=len(receipt['original_actions']),
        final_blood_pools=['BR_R54_Ground_Blood',receipt['horse_pool']],
        coverage=result['coverage']+' Plus unchanged source action fingerprints, 449 measured skin-anchor/arrow-axis/exposed-arrow ground samples and two fully grown final blood pools.')
    (OUT/'saved_checks.json').write_text(json.dumps(result,indent=2),encoding='utf-8')
    print('## R55 saved arrow attachment/ground/unchanged-motion checks passed',flush=True)

def proof():
    d.OUT=OUT;d.proof()

def render():
    d.OUT=OUT;d.render()

if __name__=='__main__':
    mode=sys.argv[sys.argv.index('--')+1] if '--' in sys.argv else 'inspect'
    {'inspect':inspect,'build':build,'check':check,'proof':proof,'render':render}[mode]()
