"""Action-specific native65 bow rig with copies of current fitted artwork.

Never disable the current71 rig's guards. The unguarded65 source already owns
the approved complete bow action. Fold only absent intermediate Twist weights
onto their original deform forearms on copied artwork; preserve all originals.
"""
from pathlib import Path
import bpy,json,numpy as np,hashlib,sys,importlib.util
from mathutils import Matrix
H=Path(__file__).resolve().parent;O=Path('C:/Users/danjo/AppData/Local/CodexArt/shcde-mameluke-design/design_r112')
ACTOR='Mameluke_R111_Current_Outfit_Melee_Rig';NEW='Mameluke_R112_Original_Bow_Action_Rig'
def sha(p):
    with Path(p).open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def err(a,b):return float(np.max(np.abs(np.asarray(a)-np.asarray(b))))
def load(n,p):
    s=importlib.util.spec_from_file_location(n,p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
def bone_mount(ob,rig,bone,mount):
    ob.animation_data_clear();ob.parent=rig;ob.parent_type='BONE';ob.parent_bone=bone
    ob.matrix_parent_inverse=Matrix.Identity(4);ob.matrix_basis=Matrix.Identity(4);bpy.context.view_layer.update()
    native=ob.matrix_world.copy();desired=rig.matrix_world@rig.pose.bones[bone].matrix
    ob.matrix_parent_inverse=native.inverted()@desired;ob.matrix_basis=Matrix(mount);bpy.context.view_layer.update()
    assert err(desired.inverted()@ob.matrix_world,mount)<2e-5
def open_style(style):
    z=json.loads((H.parent/'design_r111/CURRENT_REVIEW.json').read_text())['native_banks'][style]
    assert sha(z['scene'])==z['sha256'];bpy.ops.wm.open_mainfile(filepath=z['scene'])
    rig=bpy.data.objects[ACTOR];base={b.name:b.matrix_basis.copy() for b in rig.pose.bones}
    for ob in bpy.data.objects:
        if ob.animation_data:ob.animation_data.action=None
    for b in rig.pose.bones:b.matrix_basis=base[b.name]
    with bpy.data.libraries.load('D:/CodexArt/shcde-mameluke-design/design_r62/Mameluke_R62_Diagonal_Lance_Under_Shield.blend',link=False) as (src,dst):dst.objects=['Shared_Humanoid_CC0_Rig','BR_Bow']
    source=dst.objects[0];source.name=NEW;bpy.context.scene.collection.objects.link(source);source.animation_data_clear()
    bow=dst.objects[1];bow.name='Mameluke_R112_Drawn_Bow';bpy.context.scene.collection.objects.link(bow);bow.parent=None;bow.matrix_world=Matrix.Identity(4)
    for n in source.data.bones:
        assert n.name in rig.data.bones and err(n.matrix_local,rig.data.bones[n.name].matrix_local)<2e-6,n.name
    objects=[];weights=[];hidden=[];mapping={}
    for ob in list(bpy.context.scene.objects):
        if ob in [rig,source,bow] or ob.hide_render or ob.type not in ['MESH','CURVE']:continue
        owned=ob.parent==rig or any(m.type=='ARMATURE' and m.object==rig for m in ob.modifiers)
        if not owned:continue
        cp=ob.copy();cp.data=ob.data.copy();cp.name='R112_'+style+'_'+ob.name;bpy.context.scene.collection.objects.link(cp);cp.animation_data_clear()
        if cp.parent==rig:cp.parent=source
        for m in cp.modifiers:
            if m.type=='ARMATURE' and m.object==rig:m.object=source
        if cp.type=='MESH':
            for old,new in [('CAT_R1_ARM_R_Twist','lowerarm_r'),('MAM_R19_ARM_L_Twist','lowerarm_l')]:
                group=cp.vertex_groups.get(old)
                if group:
                    target=cp.vertex_groups.get(new) or cp.vertex_groups.new(name=new);selected=[]
                    for v in cp.data.vertices:
                        w=sum(q.weight for q in v.groups if q.group==group.index)
                        if w>1e-8:
                            before=sum(q.weight for q in v.groups if q.group==target.index);target.add([v.index],before+w,'REPLACE');selected.append(v.index)
                    if selected:group.remove(selected)
                    weights.append({'object':cp.name,'source':old,'native_deform':new,'vertices':len(selected)})
        cp.hide_render=False;cp.hide_set(False);mapping[ob.name]=cp.name;objects.append(cp);ob.hide_render=True;hidden.append(ob.name)
    assert len(objects)>20
    # Complete fitted neck offset is local to the current outfit and stays with
    # that outfit. Source full-body rotations, including head looks, stay native.
    neck_offset=base['neck_01'].translation.copy()
    presets=json.loads(bpy.context.scene['Mameluke_R108_presets'])
    sword=bpy.data.objects[mapping['Mameluke_Sabre_Roll_Corrected_R10']]
    bone_mount(sword,source,'pelvis',presets[style+'_lance_relaxed']['mounts']['Mameluke_Sabre_Roll_Corrected_R10'])
    for m in sword.modifiers:
        if m.type=='NODES':m.show_render=m.show_viewport=True
    mount=json.loads((H.parent/'design_r62/mount.json').read_text())
    shield=bpy.data.objects[mapping['Mameluke_Seljuk_Eagle_Shield_R28']];bone_mount(shield,source,'spine_03',mount['shield_rel_spine'])
    original_lance=bpy.data.objects['Mameluke_Arabic_Lance_R42'];lance=original_lance.copy();lance.data=original_lance.data.copy();lance.name='Mameluke_R112_Stowed_Lance';bpy.context.scene.collection.objects.link(lance);original_lance.hide_render=True;lance.hide_render=True
    # Keep the source lance rather than replacing its 3.2m staff or mount.
    bone_mount(lance,source,'spine_03',mount['rel_spine'])
    for n in ['Mameluke_R38_BR_Braced_Bowstring','Mameluke_R38_BR_Cavalry_Bow','Mameluke_Original_Round_VikingShieldHandle_R16']:
        bpy.data.objects[mapping[n]].hide_render=True
    source.hide_render=True
    bpy.context.scene.render.fps=30
    return {'style':style,'source':z,'rig':source,'mapping':mapping,'copies':objects,'hidden_originals':hidden,'weight_adapter':weights,'neck_offset':neck_offset,'bow':bow,'lance':lance,'shield':shield}
def apply(x,data,i,loadout='saber'):
    rig=x['rig'];names=list(data['names'])
    for j,n in enumerate(names):rig.pose.bones[n].matrix_basis=Matrix(data['basis'][i,j])
    rig.pose.bones['neck_01'].location=x['neck_offset']
    horse=bpy.data.objects['AnimalArmature'];horse.matrix_world=Matrix(data['horse_world'][i])
    for j,n in enumerate(list(data['horse_names'])):horse.pose.bones[n].matrix_basis=Matrix(data['horse_basis'][i,j])
    x['lance'].hide_render=loadout!='lance'
    x['bow'].data.vertices.foreach_set('co',data['bow_vertices'][i].ravel());x['bow'].data.update()
    if 'gear' in x:
        for j,ob in enumerate(x['gear']):ob.data.vertices.foreach_set('co',data['gear_'+str(j)][i].ravel());ob.data.update()
        string=x['string'];string.data.clear_geometry();string.data.from_pydata(data['string_vertices_'+str(i)].tolist(),[],data['string_triangles_'+str(i)].tolist());string.data.update();string.hide_render=False
        x['arrow'].matrix_world=Matrix(data['arrow_world'][i]);x['arrow'].hide_render=not bool(data['arrow_visible'][i])
    bpy.context.view_layer.update()
    assert err(rig.pose.bones['hand_r'].matrix,data['posed'][i,names.index('hand_r')])<2e-5,'Native hand changed'
    assert err(rig.pose.bones['pelvis'].matrix,data['posed'][i,names.index('pelvis')])<2e-5,'Native seat changed'
    chain=['clavicle_l','upperarm_l','lowerarm_l','hand_l','clavicle_r','upperarm_r','lowerarm_r','hand_r','pelvis']
    fingers=[n for n in names if n.startswith(('index_','middle_','ring_','pinky_','thumb_'))];assert len(fingers)==40
    arm_error=max(err(rig.pose.bones[n].matrix,data['posed'][i,names.index(n)]) for n in chain)
    finger_error=max(err(rig.pose.bones[n].matrix_basis,data['basis'][i,names.index(n)]) for n in fingers)
    assert max(arm_error,finger_error)<2e-5
    return {'right_palm_error':err(rig.pose.bones['hand_r'].matrix,data['posed'][i,names.index('hand_r')]),'seat_error':err(rig.pose.bones['pelvis'].matrix,data['posed'][i,names.index('pelvis')]),'complete_original_arm_chain_error':arm_error,'original_bow_forty_finger_basis_error':finger_error}

def install_mode(x,mode,record):
    asset=json.loads((H/(mode+'_gear_asset.json')).read_text());assert sha(asset['scene'])==asset['sha256']
    keep={ob.name for ob in x['copies']}|{x['bow'].name,x['lance'].name}
    for ob in bpy.context.scene.objects:
        if ob.type in ['MESH','CURVE'] and ob.name not in keep:ob.hide_render=True
    # Resolve palette by original component role, retaining current armor colors.
    cap=json.loads((H.parent/'design_r110/capture_receipt.json').read_text())['saber']
    roles={z['original_role']:n for n,z in cap['display'].items()}
    gearnames=asset['objects']
    with bpy.data.libraries.load(asset['scene'],link=False) as (src,dst):dst.objects=gearnames
    loaded=[];palette=[]
    overrides={'R50_Physics_Cataphract_R6_Front_Quarter_Armor':'Cataphract_R6_Front_Quarter_Armor','R50_Physics_Cataphract_R7_Hind_Quarter_Armor':'Cataphract_R7_Hind_Quarter_Armor','Cataphract_R6_Front_Quarter_Armor_Simulated_Leather_Edges':'Cataphract_R15_Split_Front_Leather_Hem','Cataphract_R7_Hind_Quarter_Armor_Simulated_Leather_Edges':'Cataphract_R10_Hind_Leather_Hem','R51c_Rehung_R6_Straps_Stirrups':'Cataphract_R6_Original_Straps_Stirrups','Cataphract_R13_Upper_Tail_Lamellar_Closure_R52_Unchanged_R51j':'Cataphract_R13_Upper_Tail_Lamellar_Closure','Cataphract_R13_Arched_Tail_Opening_Leather_R52_Unchanged_R51j':'Cataphract_R13_Arched_Tail_Opening_Leather','Mameluke_R52_Surface_Anchored_Tail_Trim':'Cataphract_R13_Arched_Tail_Opening_Leather'}
    for j,ob in enumerate(dst.objects):
        assert ob is not None;bpy.context.scene.collection.objects.link(ob);ob.hide_render=False;ob.hide_set(False);loaded.append(ob)
        if j>=len(record['gear']):continue
        original=record['gear'][j];role=original.removeprefix('R57_Standing_');role=overrides.get(role,role)
        src=bpy.data.objects.get(role)
        if src and len(src.material_slots)==len(ob.material_slots):
            for k,slot in enumerate(src.material_slots):ob.material_slots[k].link='OBJECT';ob.material_slots[k].material=slot.material
        palette.append({'original':original,'current_role':role,'matched':bool(src),'materials':[s.material.name if s.material else None for s in ob.material_slots]})
    x['gear']=loaded[:len(record['gear'])];x['string']=loaded[-2];x['arrow']=loaded[-1];x['palette']=palette
    return x
