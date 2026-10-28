"""Select approved gear libraries at existing rigid forearm/death carriers.

No arm or fist posing. A returned candidate still needs complete equipped
contact review; old static shield artwork approval is not that verification.
"""
from pathlib import Path
import bpy,sys,numpy as np
from mathutils import Matrix
H=Path(__file__).resolve().parent;R=H.parents[3]
sys.path[:0]=[str(H),str(R/'art/cataphract/review/variant_fit_finish_r114')]
from loadout import n
from materials import team_depth_copy,yellow_white_paint
def white_paint_copy(material):
    # Blender truncates long derived datablock names at 63 bytes. The original
    # material has already been selected explicitly as fixed painted heraldry;
    # retain that semantic label on a short temporary copy before R114's guard.
    candidate=material.copy();candidate.name='CAT_Fixed_Paint_White_Source'
    return yellow_white_paint(candidate)
def is_paint(material):
    named=any(t in material.get('CAT_Source_Material_Name',material.name).lower() for t in ['paint','pattern'])
    # Retained R72 round shields predate the R100 paint naming convention.
    # Their authored fixed-art/team field is still explicit in the 3D graph.
    return named or bool(material.use_nodes and material.node_tree.nodes.get('Fixed_pattern_over_team_field'))
def append(key,holder):
    inp=n.read(H/'inputs.json');v=next(x for x in inp['shields'] if x['key']==key);p=R/v['library'];assert n.sha(p)==v['sha256']
    with bpy.data.libraries.load(str(p),link=False) as (a,b):b.objects=list(a.objects)
    objects=b.objects;assert all(objects)
    for o in objects:bpy.context.scene.collection.objects.link(o);o.hide_render=False;o.hide_viewport=False;o.hide_set(False)
    root=next(o for o in objects if o.type=='EMPTY');root.parent=holder;root.matrix_parent_inverse=Matrix.Identity(4);root.matrix_basis=Matrix.Identity(4)
    bpy.context.view_layer.update();return root,[o for o in objects if o.type=='MESH'],v
def rigid_similarity(source,target):
    assert source.shape==target.shape and len(source)>100
    a=source-source.mean(0);b=target-target.mean(0);u,_,vt=np.linalg.svd(a.T@b);rot=vt.T@u.T
    if np.linalg.det(rot)<0:vt[-1]*=-1;rot=vt.T@u.T
    scale=float(np.sum((a@rot.T)*b)/np.sum(a*a));assert .4<scale<2.0,('Unexpected approved shield scale',scale)
    m=np.eye(4);m[:3,:3]=rot*scale;m[:3,3]=target.mean(0)-m[:3,:3]@source.mean(0)
    error=float(np.max(np.abs(source@m[:3,:3].T+m[:3,3]-target)));assert error<.00005,('Round source vertex correspondence/rigid frame mismatch',error)
    return Matrix(m),error
def death_select(key,update,owner_palette,paint):
    """Use the retained R72 carrier/parts, never rebase a larger shield on the
    round-only ground lift. Original body/weapon/drop action curves stay exact."""
    scene=bpy.context.scene;rec=n.read(R/'art/cataphract/review/shared_shield_drop_r72/scene_receipt.json')
    found=next((v for v in rec['variants'] if v['key']==key),None)
    for v in rec['variants']:
        for name in v['parts']:
            ob=bpy.data.objects.get(name);assert ob,('Retained shared-drop part missing',name)
            ob.hide_render=True;ob.hide_set(True)
    if found:
        parts=[bpy.data.objects[name] for name in found['parts']]
        for ob in parts:ob.hide_render=False;ob.hide_set(False)
        advance=update;holder=parts[0].parent
    else:
        assert key.startswith('long_kite/'),'Unrecognized shared-drop shield'
        carrier=bpy.data.objects['Cataphract_Shield'];holder=bpy.data.objects.new('CAT_Triangle_Shared_Drop_Support',None);scene.collection.objects.link(holder)
        holder.parent=carrier;holder.matrix_parent_inverse=Matrix.Identity(4);holder.matrix_basis=Matrix.Identity(4)
        root,parts,_=append(key,holder)
        def advance(frame):
            update(frame);holder.matrix_basis=Matrix.Identity(4);bpy.context.view_layer.update()
            if frame>=15:
                bottom=min(float(n.gk.world_mesh(o)[0][:,2].min()) for o in parts)
                lift=max(0.,.001-bottom)
                if lift:holder.matrix_world=Matrix.Translation((0,0,lift))@carrier.matrix_world
            bpy.context.view_layer.update()
    if paint:
        yellow={v['key'] for v in n.read(R/'art/cataphract/review/variant_fit_finish_r114/shield_exception_receipt_C.json')['rows'] if v['color']=='Yellow'}
        copies={}
        for ob in parts:
            for slot in ob.material_slots:
                source=slot.material;cache_key=source.as_pointer()
                if cache_key not in copies:
                    # Native retained parts were already prepared by Session.select.
                    # Newly appended triangles still carry raw library materials.
                    material=source if found else team_depth_copy(source,owner_palette==6)
                    if owner_palette==4 and key in yellow and is_paint(source):material=white_paint_copy(material)
                    copies[cache_key]=material
                slot.link='OBJECT';slot.material=copies[cache_key]
    advance(scene.frame_current)
    return advance,{'key':key,'parts':[o.name for o in parts],'holder':holder.name if holder else None,'death':True,'retained_r72_source_parts':bool(found),'status':'EXACT_SHARED_DROP_SOURCE_OR_TRIANGLE_GROUND_FIT_CONTACT_REVIEW_PENDING'}
def select(key,update,owner_palette=1,death=False,paint=True):
    if death:return death_select(key,update,owner_palette,paint)
    scene=bpy.context.scene;rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];update(scene.frame_current)
    visible=[o for o in scene.objects if o.type in ['MESH','CURVE'] and not o.hide_render and not o.hide_get()]
    current=[o for o in visible if o.name.startswith(('R114_Round_','Cataphract_Round_flower_border_')) or any(slot.material and 'Sentinel_Alt_Round_R8_Source_Material' in slot.material.name for slot in o.material_slots)]
    boards=[o for o in current if o.type=='MESH' and len(o.data.vertices)==211]
    assert len(boards)==1,('Ambiguous/missing actual native round board',[(o.name,len(o.data.vertices)) for o in current if o.type=='MESH'])
    board=boards[0]
    # Frozen approved first-test round motion is the death release authority.
    old_board_world=board.matrix_world.copy();old_board_points=n.gk.world_mesh(board)[0].copy();lo=rig.matrix_world@rig.pose.bones['lowerarm_l'].matrix
    holder=bpy.data.objects.new('CAT_VARIANT_Shield_Holder',None);scene.collection.objects.link(holder)
    if key.startswith('sentinel_round/'):
        temp_root,temp_parts,_=append('sentinel_round/flower_border',holder)
        template=next(o for o in temp_parts if len(o.data.vertices)==211)
        a=np.array([(template.matrix_world@v.co)[:] for v in template.data.vertices]);b=np.array([(board.matrix_world@v.co)[:] for v in board.data.vertices])
        fit,error=rigid_similarity(a,b)
        for o in temp_parts:o.hide_render=True;o.hide_set(True)
        temp_root.hide_set(True)
        root,parts,entry=append(key,holder)
        # Preserve the actual approved palm grip/support curves. The isolated
        # library's old77-vertex grip is the superseded attachment, not current.
        for o in parts:
            if len(o.data.vertices)==77:o.hide_render=True;o.hide_set(True)
        parts=[o for o in parts if not o.hide_render]
        holder.matrix_world=fit
        for o in current:
            if o.type=='MESH':o.hide_render=True
    else:
        fit=Matrix(n.read(R/'art/cataphract/review/shield_forearm_fit_r105/fit_c_receipt.json')['shield_lowerarm_relative']);error=None
        holder.matrix_world=lo@fit;root,parts,entry=append(key,holder)
        for o in current:o.hide_render=True
        if key.startswith('almond_kite/'):
            # The approved C fitting extended existing rear straps while keeping
            # original board feet fixed. Apply that exact scoped derived recipe;
            # original library meshes/UVs stay untouched on disk.
            scale=float(sum(fit.to_scale())/3);d=.16/scale
            for o in parts:
                selected=set()
                for p in o.data.polygons:
                    if 'Straps' in o.data.materials[p.material_index].name:selected.update(p.vertices)
                if not selected:continue
                o.data=o.data.copy();to_root=o.matrix_basis.copy();to_part=to_root.inverted()
                for i in selected:
                    p=to_root@o.data.vertices[i].co;t=max(0.,min(1.,p.y/.014));p.y+=d*t*t*(3-2*t);o.data.vertices[i].co=to_part@p
    bpy.context.view_layer.update();world=holder.matrix_world.copy();relative=lo.inverted()@world
    yellow={v['key'] for v in n.read(R/'art/cataphract/review/variant_fit_finish_r114/shield_exception_receipt_C.json')['rows'] if v['color']=='Yellow'}
    materials={}
    for o in (parts if paint else []):
        for slot in o.material_slots:
            source=slot.material
            if source.name not in materials:
                m=team_depth_copy(source,owner_palette==6)
                if owner_palette==4 and key in yellow and is_paint(source):m=white_paint_copy(m)
                materials[source.name]=m
            slot.link='OBJECT';slot.material=materials[source.name]
    def advance(frame):
        update(frame)
        if death:
            motion,_=rigid_similarity(old_board_points,n.gk.world_mesh(board)[0])
            holder.matrix_world=motion@world
        else:holder.matrix_world=rig.matrix_world@rig.pose.bones['lowerarm_l'].matrix@relative
        bpy.context.view_layer.update()
    advance(scene.frame_current)
    return advance,{'key':key,'parts':[o.name for o in parts],'holder':holder.name,'round_rigid_correspondence_max_error_m':error,'death':death,'status':'SOURCE_ATTACHMENT_CANDIDATE_COMPLETE_CONTACT_REVIEW_PENDING'}
