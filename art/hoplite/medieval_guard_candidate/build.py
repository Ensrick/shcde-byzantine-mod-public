"""Fit the supplied guard torso/shoulders/belt/skirt, preserving Hoplite motion."""
import sys,json,hashlib
from pathlib import Path
import bpy,bmesh,numpy as np
from mathutils import Matrix,Vector
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2]
sys.path[:0]=[str(HERE),str(HERE.parent/'actions'),str(HERE.parent/'gear')]
import b1_common as b1
import b2_common as b2
import b3_common
import beard_variant
import materials
import skirt_fit
import sleeve_colour

FIT_SCALE=(.40,.36,.354)
FIT_Z=-.142
HIDDEN=['Byzantine_Quilted_Cuirass','Male_Peasant_Body','Shared_Humanoid_Rectangular_Buckle','Byzantine_Mail_Front_Slit_Liner']
PART='Hoplite_Guard_Torso'
UNDERSHIRT='Hoplite_Guard_Undershirt'

def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()

def main():
    base=HERE.parent/'collar_removal_candidate/hoplite_no_throat_bib.blend'
    provenance=json.loads((base.parent/'manifest.json').read_text(encoding='utf-8'))
    assert Path(bpy.data.filepath).resolve()==base.resolve() and sha(base)==provenance['candidate_sha256']
    original=list(bpy.data.objects);protected=[o for o in original if o.name not in HIDDEN]
    fingerprint=beard_variant.protected_digest(protected)
    rig=bpy.data.objects['Shared_Humanoid_CC0_Rig']
    assert 'Byzantine_Mail_Gorget' not in bpy.data.objects
    probe=json.loads((HERE/'donor_probe.json').read_text(encoding='utf-8'))['objects'][0]
    selection=json.loads((HERE/'selection.json').read_text(encoding='utf-8'))
    chosen=set(selection['source_faces'])
    assert len(chosen)==68312
    vertex_components={v:c['id'] for c in probe['components'] for v in c['vertex_ids']}
    with bpy.data.libraries.load(str(HERE/'source/guard_imported.blend'),link=False) as (src,dst):dst.objects=['Char']
    obj=dst.objects[0];bpy.context.scene.collection.objects.link(obj);bpy.context.view_layer.update()
    obj.name=PART;obj.data=obj.data.copy()
    material_report=materials.apply(obj)
    source_transform=obj.matrix_basis.copy()
    obj.data.transform(source_transform)
    obj.parent=rig;obj.parent_type='OBJECT';obj.matrix_parent_inverse=Matrix.Identity(4);obj.matrix_basis=Matrix.Identity(4)
    bm=bmesh.new();bm.from_mesh(obj.data);bm.faces.ensure_lookup_table();bm.verts.ensure_lookup_table()
    fid=bm.faces.layers.int.new('guard_source_face');vid=bm.verts.layers.int.new('guard_source_vertex')
    cid=bm.verts.layers.int.new('guard_source_component')
    for f in bm.faces:f[fid]=f.index+1
    for v in bm.verts:v[vid]=v.index+1;v[cid]=vertex_components[v.index]
    bmesh.ops.delete(bm,geom=[f for f in bm.faces if f.index not in chosen],context='FACES')
    bmesh.ops.delete(bm,geom=[v for v in bm.verts if not v.link_faces],context='VERTS')
    bm.to_mesh(obj.data);bm.free();obj.data.update()
    assert len(obj.data.vertices)==68425 and len(obj.data.polygons)==68312
    comp_ids=[v.value for v in obj.data.attributes['guard_source_component'].data]
    by_component={}
    for v in obj.data.vertices:
        v.co=Vector((v.co.x*FIT_SCALE[0],v.co.y*FIT_SCALE[1],v.co.z*FIT_SCALE[2]+FIT_Z))
        by_component.setdefault(comp_ids[v.index],[]).append(v.index)
    # Fit the outer articulated shoulder pieces to the real asymmetric rest arms.
    core_components={107,113,132,146}
    shoulder_components=[c for c in probe['components'] if c['materials']==[3] and c['id'] not in core_components]
    rotations=[]
    for c in shoulder_components:
        indices=by_component[c['id']]
        side='l' if (c['bbox'][0][0]+c['bbox'][1][0])/2>0 else 'r'
        sign=1 if side=='l' else -1
        pivot=Vector((sign*.60*FIT_SCALE[0],.07*FIT_SCALE[1],4.20*FIT_SCALE[2]+FIT_Z))
        bone=rig.data.bones['upperarm_'+side]
        target=bone.head_local+Vector((0,0,.025))
        donor_axis=Vector((sign*.40,0,-1)).normalized()
        target_axis=(bone.tail_local-bone.head_local).normalized()
        rotation=donor_axis.rotation_difference(target_axis)
        for i in indices:obj.data.vertices[i].co=target+rotation@(obj.data.vertices[i].co-pivot)
        rotations.append({'component':c['id'],'side':side,'rotation_wxyz':list(rotation),'source_anchor':list(pivot),'target_anchor':list(target)})
    obj.data.update()
    skirt_report=skirt_fit.fit(obj,by_component[1],bpy.data.objects['Male_Peasant_Body'],rig)
    obj.data.update()
    # Deforming under-skirt; torso/chest straps must not inherit nearby arm weights.
    sources=[bpy.data.objects[n] for n in ('Male_Peasant_Body','Male_Peasant_Legs')]
    influences,error=b1.gk.transfer_weights(obj,sources)
    assert error<1e-5 and influences<=4
    group_names={g.index:g.name for g in obj.vertex_groups}
    for component,indices in by_component.items():
        if component==1:
            for group in obj.vertex_groups:group.remove(indices)
            for i in indices:
                vertex=obj.data.vertices[i]
                leg_share=.90*max(0.,min(1.,(.98-vertex.co.z)/.18))
                left=max(0.,min(1.,(vertex.co.x+.08)/.16))
                for name,weight in (('pelvis',1-leg_share),('thigh_l',leg_share*left),('thigh_r',leg_share*(1-left))):
                    if weight>1e-8:
                        group=obj.vertex_groups.get(name) or obj.vertex_groups.new(name=name)
                        group.add([i],weight,'REPLACE')
            continue
        if component in {c['id'] for c in shoulder_components}:
            side=next(r['side'] for r in rotations if r['component']==component)
            weights={'upperarm_'+side:.85,'clavicle_'+side:.15}
        elif component==107:
            for group in obj.vertex_groups:group.remove(indices)
            for i in indices:
                t=max(0.,min(.35,(obj.data.vertices[i].co.z-1.32)/.20))
                for name,weight in (('spine_03',1-t),('neck_01',t)):
                    if weight>0:
                        group=obj.vertex_groups.get(name) or obj.vertex_groups.new(name=name)
                        group.add([i],weight,'REPLACE')
            continue
        else:
            center_z=sum(obj.data.vertices[i].co.z for i in indices)/len(indices)
            stations=[(.85,'pelvis'),(.98,'spine_01'),(1.12,'spine_02'),(1.27,'spine_03')]
            if center_z<=stations[0][0]:weights={stations[0][1]:1.}
            elif center_z>=stations[-1][0]:weights={stations[-1][1]:1.}
            else:
                a,b=next((a,b) for a,b in zip(stations,stations[1:]) if a[0]<=center_z<=b[0])
                t=(center_z-a[0])/(b[0]-a[0]);weights={a[1]:1-t,b[1]:t}
        for group in obj.vertex_groups:group.remove(indices)
        for name,weight in weights.items():
            group=obj.vertex_groups.get(name) or obj.vertex_groups.new(name=name);group.add(indices,weight,'REPLACE')
    influences,error=b1.gk.influence_stats(obj);assert error<1e-5 and influences<=4
    modifier=obj.modifiers.new('Hoplite shared rig','ARMATURE');modifier.object=rig;modifier.use_deform_preserve_volume=True
    obj['anatomy_role']='guard torso, shoulder armor, belt and skirt'
    obj['source_archive']='medieval-guard.zip';obj['attribution_status']='source link/creator/license requested; local preview only'
    # Keep the original brown tunic beneath open armor edges, excluding its replaced skirt.
    original_body=bpy.data.objects['Male_Peasant_Body']
    shirt=original_body.copy();shirt.data=original_body.data.copy();shirt.name=UNDERSHIRT
    bpy.context.scene.collection.objects.link(shirt)
    shirt.hide_render=False;shirt.hide_viewport=False
    bm=bmesh.new();bm.from_mesh(shirt.data)
    bmesh.ops.delete(bm,geom=[f for f in bm.faces if f.material_index==0],context='FACES')
    bmesh.ops.delete(bm,geom=[v for v in bm.verts if not v.link_faces],context='VERTS')
    bm.to_mesh(shirt.data);bm.free()
    for v in shirt.data.vertices:
        v.co.x*=.80;v.co.y*=.80;v.co.z=1.+.97*(v.co.z-1.)
    # Match the retained underlayer to the already approved brown sleeve recipe.
    legs=bpy.data.objects['Male_Peasant_Legs'];image=bpy.data.images['T_Peasant_BaseColor']
    width,height=image.size;pixels=np.asarray(image.pixels[:]).reshape(height,width,4)
    uv=legs.data.uv_layers.active.data
    points=np.array([np.mean([tuple(uv[i].uv) for i in p.loop_indices],axis=0) for p in legs.data.polygons])
    xy=np.floor(points*np.array([width,height])).astype(int)
    target=np.median(sleeve_colour.linear(pixels[xy[:,1]%height,xy[:,0]%width,:3]),axis=0)
    linen=shirt.data.materials[1].copy();linen.name='Guard_Brown_Undershirt'
    nodes=linen.node_tree.nodes;links=linen.node_tree.links
    shader=next(n for n in nodes if n.type=='BSDF_PRINCIPLED')
    for link in list(shader.inputs['Base Color'].links):links.remove(link)
    shader.inputs['Base Color'].default_value=(*target,1.)
    shirt.data.materials[1]=linen
    hidden={}
    for name in HIDDEN:
        old=bpy.data.objects[name];hidden[name]={'render':old.hide_render,'viewport':old.hide_viewport}
        old.hide_render=True;old.hide_viewport=True
    assert fingerprint==beard_variant.protected_digest(protected)
    assert 'Byzantine_Mail_Gorget' not in bpy.data.objects
    for image in bpy.data.images:
        if image.users and image.source=='FILE' and not image.packed_file:image.pack()
    bpy.context.view_layer.update()
    path=HERE/'hoplite_guard_torso_r1.blend'
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(path),compress=True)
    manifest={'object':beard_variant.OBJECT,'variant':'black_beard','candidate':str(path),'candidate_sha256':sha(path),
              'source':str(base),'source_sha256':sha(base),'approved_look_provenance':provenance,
              'guard_source':{'archive_sha256':'8bb80c79e0149620e590d1c2d1335e4c53d2c169318fd4c966a5f766578aba01','fbx_sha256':sha(HERE/'source/unpacked/Character_Enemy.FBX'),'source_faces':68312,'retained_vertices':68425,'parts':selection['regions'],'attribution':'pending user source link'},
              'torso_fit':{'scale_xyz':FIT_SCALE,'z_offset':FIT_Z,'shoulder_components':rotations,'hidden_old_parts':hidden,'weights_max_influences':influences,'weights_max_sum_error':error,'materials':material_report,
                           'core_components':sorted(core_components),'skirt_fit':skirt_report,'retained_undershirt':UNDERSHIRT,
                           'lamella_skinning':'component-constant spine/pelvis weights at z stations .85/.98/1.12/1.27; rigid outer pauldrons follow upperarm .85/clavicle .15'},
              'protected_other_objects_sha256':fingerprint,'builder_sha256':sha(Path(__file__)),
              'status':'Guard torso fitting proposal; approved helmet/beard/motions retained; no installation'}
    (HERE/'manifest.json').write_text(json.dumps(manifest,indent=2),encoding='utf-8')
    print('## Fitted guard',len(obj.data.vertices),'vertices,',len(obj.data.polygons),'faces; protected fingerprint preserved',flush=True)

if __name__=='__main__':main()
