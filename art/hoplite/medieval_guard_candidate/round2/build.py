"""Roomier rigid torso, cleared shoulder plates, original skirt and shorter helmet mail."""
import sys,json,hashlib
from pathlib import Path
import bpy,bmesh,numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE.parent),str(HERE.parents[1]/'actions'),str(HERE.parents[1]/'gear'),str(HERE.parents[1]/'sprites')]
import b1_common as b1
import b2_common as b2
import b3_common
import beard_variant
import render_sprites as rs

PART='Hoplite_Guard_Torso'
SHOULDERS=set(range(108,146))-{113,132}
EXCLUDED={PART,'Male_Peasant_Body','Byzantine_Mail_Front_Slit_Liner','Byzantine_Fitted_Helmet','Hoplite_Guard_Undershirt'}
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def replace_weights(obj,indices,weights):
    for g in obj.vertex_groups:g.remove(indices)
    for name,weight in weights.items():
        group=obj.vertex_groups.get(name) or obj.vertex_groups.new(name=name)
        group.add(indices,weight,'REPLACE')

def arm_envelopes(ctx):
    """Union of sampled proximal sleeve surfaces expressed in each rigid upper-arm frame."""
    objects=[bpy.data.objects['Male_Peasant_Arms']]
    selections={}
    for obj in objects:
        obj.data.calc_loop_triangles()
        for side in ('l','r'):
            names={'upperarm_'+side,'clavicle_'+side,'upperarm_twist_01_'+side}
            groups={g.index for g in obj.vertex_groups if g.name in names}
            ids={v.index for v in obj.data.vertices if sum(g.weight for g in v.groups if g.group in groups)>.20}
            tris=[tuple(t.vertices) for t in obj.data.loop_triangles if any(i in ids for i in t.vertices)]
            selections[obj.name,side]=tris
            assert tris,(obj.name,side,'empty proximal sleeve selection')
    saved=b1.capture(ctx.rig)
    coords={'l':[],'r':[]};triangles={'l':[],'r':[]}
    samples=[]
    for source,action,phases in [('b6_rest_relaxed/D3/rest.json','Hoplite_B6_Rest_Relaxed_D3_Phases',[20]),
                               ('b3/walk.json','Hoplite_B3_Walk_Phases',range(16)),
                               ('run_candidate/round2/run.json','Hoplite_Run_Phases',range(16))]:
        poses,_,_=rs.load_block({'blocks':{'clip':{'source':source,'action':action}}},'clip')
        for phase in phases:
            b1.apply_pose(ctx,poses[phase]);samples.append([action,phase])
            for obj in objects:
                world,_=b1.gk.world_mesh(obj)
                for side in ('l','r'):
                    bone=ctx.rig.data.bones['upperarm_'+side]
                    skin=ctx.rig.matrix_world @ ctx.rig.pose.bones[bone.name].matrix @ bone.matrix_local.inverted()
                    inverse=np.array(skin.inverted())
                    points=world @ inverse[:3,:3].T + inverse[:3,3]
                    offset=len(coords[side]);coords[side].extend(points.tolist())
                    triangles[side].extend(tuple(i+offset for i in t) for t in selections[obj.name,side])
    b1.apply_pose(ctx,saved)
    return {side:BVHTree.FromPolygons(coords[side],triangles[side],all_triangles=True) for side in ('l','r')},samples

def main():
    base=HERE.parent/'hoplite_guard_torso_r1.blend'
    old=json.loads((HERE.parent/'manifest.json').read_text(encoding='utf-8'))
    assert Path(bpy.data.filepath).resolve()==base.resolve() and sha(base)==old['candidate_sha256']
    protected=[o for o in bpy.data.objects if o.name not in EXCLUDED]
    fingerprint=beard_variant.protected_digest(protected)
    ctx=b1.Ctx();obj=bpy.data.objects[PART]
    # Refit the shoulder articulation from the original donor, not from a deformed trial.
    trees,samples=arm_envelopes(ctx)
    with bpy.data.libraries.load(str(HERE.parent/'source/guard_imported.blend'),link=False) as (src,dst):dst.objects=['Char']
    donor=dst.objects[0]
    source_points=[donor.matrix_basis @ v.co for v in donor.data.vertices]
    source_ids=[v.value-1 for v in obj.data.attributes['guard_source_vertex'].data]
    source_by_id={source_ids[v.index]:source_points[source_ids[v.index]] for v in obj.data.vertices}
    # Rivets belong to the closest source plate/strap; sign of X alone misassigned some.
    probe=json.loads((HERE.parent/'donor_probe.json').read_text(encoding='utf-8'))['objects'][0]
    parents={c['id']:c for c in probe['components'] if c['id'] in {107,108,109,110,111,112,113,127,128,129,130,131,132,146}}
    parent_trees={c:BVHTree.FromPolygons([list(p) for p in source_points],
                                      [list(donor.data.polygons[i].vertices) for i in row['face_ids']]) for c,row in parents.items()}
    rivet_parents={}
    for row in probe['components']:
        if row['id'] in set(range(114,127))|set(range(133,146)):
            center=sum((source_points[i] for i in row['vertex_ids']),Vector())/len(row['vertex_ids'])
            rivet_parents[row['id']]=min(parent_trees,key=lambda c:parent_trees[c].find_nearest(center)[3])
    bpy.data.objects.remove(donor)
    obj.data=obj.data.copy()
    bm=bmesh.new();bm.from_mesh(obj.data)
    cid=bm.verts.layers.int['guard_source_component']
    bmesh.ops.delete(bm,geom=[f for f in bm.faces if all(v[cid]==1 for v in f.verts)],context='FACES')
    bmesh.ops.delete(bm,geom=[v for v in bm.verts if not v.link_faces],context='VERTS')
    bm.to_mesh(obj.data);bm.free()
    assert len(obj.data.vertices)==67905 and len(obj.data.polygons)==67844
    by_component={}
    for v,c in zip(obj.data.vertices,obj.data.attributes['guard_source_component'].data):
        by_component.setdefault(c.value,[]).append(v.index)
    shoulder_records=[]
    for component,ids in by_component.items():
        if component in SHOULDERS:
            parent=rivet_parents.get(component,component)
            parent_bbox=parents[parent]['bbox']
            side='l' if (parent_bbox[0][0]+parent_bbox[1][0])/2>0 else 'r'
            sign=1 if side=='l' else -1
            bone=ctx.rig.data.bones['upperarm_'+side];axis=(bone.tail_local-bone.head_local).normalized()
            fixed_roof=parent in {108,112,127,131}
            core_detail=parent in {107,113,132,146}
            changes=[]
            pivot=Vector((sign*.60*.40,.07*.36,4.20*.354-.142))
            target=ctx.rig.data.bones['clavicle_'+side].tail_local+Vector((sign*.005,0,.010)) if fixed_roof else bone.head_local+Vector((0,0,.025))
            rotation=Vector((sign*.40,0,-1)).normalized().rotation_difference(axis)
            original_ids=obj.data.attributes['guard_source_vertex'].data
            for i in ids:
                v=obj.data.vertices[i];oldco=v.co.copy()
                p=source_by_id[original_ids[i].value-1]
                fitted=Vector((p.x*.40,p.y*.36,p.z*.354-.142))
                if core_detail:
                    fitted.x*=1.07;fitted.y*=1.07;fitted.z=1.16+(fitted.z-1.16)*1.02
                elif fixed_roof:
                    fitted=target+(fitted-pivot)*1.07
                else:
                    fitted=target+rotation@(fitted-pivot)
                    origin=bone.head_local+axis*(fitted-bone.head_local).dot(axis)
                    radial=fitted-origin
                    fitted=origin+radial*1.25
                    if radial.length>1e-5:fitted+=radial.normalized()*.012
                    direction=radial.normalized();cursor=origin.copy();travelled=0.;furthest=0.
                    for _ in range(20):
                        hit,normal,face,travel=trees[side].ray_cast(cursor,direction,max(0.,.18-travelled))
                        if hit is None:break
                        travelled=(hit-origin).length
                        if travelled>.175:break
                        furthest=max(furthest,travelled)
                        cursor=hit+direction*.0001;travelled+=.0001
                    if furthest:
                        radius=(fitted-origin).length
                        layer={109:0.,128:0.,110:.004,129:.004,111:.008,130:.008}.get(parent,0.)
                        fitted=origin+direction*max(radius,furthest+.017+layer+.15*radius)
                v.co=fitted
                changes.append((v.co-oldco).length)
            weights={'spine_02':.5,'spine_03':.5} if core_detail else {'clavicle_'+side:1.} if fixed_roof else {'upperarm_'+side:1.}
            replace_weights(obj,ids,weights)
            shoulder_records.append({'component':component,'source_parent_component':parent,'side':side,'vertices':len(ids),'articulation':weights,'max_rest_refit_m':max(changes)})
        else:
            for i in ids:
                v=obj.data.vertices[i]
                v.co.x*=1.07;v.co.y*=1.07
                if component<443:v.co.z=1.16+(v.co.z-1.16)*1.02
            if component>=443:
                replace_weights(obj,ids,{'pelvis':.25,'spine_01':.75})
            else:
                replace_weights(obj,ids,{'spine_02':.5,'spine_03':.5})
    obj.data.update()
    # Remove only the replaced shoulder pads from the duplicated old underlayer.
    # The original arm/sleeve surfaces remain intact and are included in clearance checks.
    shirt=bpy.data.objects['Hoplite_Guard_Undershirt'];shirt.data=shirt.data.copy()
    bm=bmesh.new();bm.from_mesh(shirt.data)
    pad_faces=[f for f in bm.faces if abs(f.calc_center_median().x)>.13 and f.calc_center_median().z>1.24]
    removed_underlayer_faces=len(pad_faces)
    bmesh.ops.delete(bm,geom=pad_faces,context='FACES')
    bmesh.ops.delete(bm,geom=[v for v in bm.verts if not v.link_faces],context='VERTS')
    bm.to_mesh(shirt.data);bm.free()
    # Original tunic mesh and original motion skinning; expose only its actual skirt.
    body=bpy.data.objects['Male_Peasant_Body']
    skirt_ids=sorted({v for p in body.data.polygons if p.material_index==0 for v in p.vertices})
    assert len(skirt_ids)==1505
    group=body.vertex_groups.new(name='Guard_Restore_Original_Skirt');group.add(skirt_ids,1.,'REPLACE')
    mask=body.modifiers.new('Original skirt only','MASK');mask.vertex_group=group.name
    body.hide_render=False;body.hide_viewport=False
    bpy.data.objects['Byzantine_Mail_Front_Slit_Liner'].hide_render=False
    bpy.data.objects['Byzantine_Mail_Front_Slit_Liner'].hide_viewport=False
    # Lower mail only: crown, band, upper curtain, UVs and weights remain exact.
    helmet=bpy.data.objects['Byzantine_Fitted_Helmet'];helmet.data=helmet.data.copy()
    mail_ids={v for p in helmet.data.polygons if p.material_index==1 for v in p.vertices}
    bottom=min(helmet.data.vertices[i].co.z for i in mail_ids);anchor=1.620
    changed_mail=[]
    for i in sorted(mail_ids):
        v=helmet.data.vertices[i]
        if v.co.z<anchor:
            v.co.z+=.040*(anchor-v.co.z)/(anchor-bottom);changed_mail.append(i)
    bpy.context.view_layer.update()
    assert beard_variant.protected_digest(protected)==fingerprint
    path=HERE/'hoplite_guard_refit_r2.blend'
    bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=str(path),compress=True)
    manifest={'object':beard_variant.OBJECT,'variant':'black_beard','candidate':str(path),'candidate_sha256':sha(path),
              'source':str(base),'source_sha256':sha(base),'source_provenance':old,
              'changes':{'torso_width_depth_scale':1.07,'torso_height_scale':1.02,'main_cuirass_skinning':'uniform spine_02 .5 / spine_03 .5, dual quaternion: single rigid transform',
                         'belt_skinning':'uniform pelvis .25 / spine_01 .75','shoulders':shoulder_records,'shoulder_envelope_samples':samples,
                         'underlayer_replaced_old_shoulder_pad_faces_removed':removed_underlayer_faces,
                         'skirt':'Original Male_Peasant_Body material 0 and original slit liner; donor skirt removed',
                         'helmet_mail_hem_raise_m':.040,'helmet_mail_fixed_above_local_z':anchor,'helmet_mail_changed_vertex_ids':changed_mail},
              'protected_object_sha256':fingerprint,'builder_sha256':sha(Path(__file__)),
              'status':'Roomier guard torso refit; original skirt and shorter helmet curtain; author review pending; no atlas/install'}
    (HERE/'manifest.json').write_text(json.dumps(manifest,indent=2),encoding='utf-8')
    print('## R2 saved',len(obj.data.vertices),'vertices;',len(changed_mail),'lower mail vertices; original skirt restored',flush=True)

if __name__=='__main__':main()
