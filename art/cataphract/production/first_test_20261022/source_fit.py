"""Read-only source preparation. No body-action authoring or native scene saves."""
from pathlib import Path
import sys,json
import bpy
import numpy as np
from mathutils import Matrix
H=Path(__file__).resolve().parent;R=H.parents[3];P=H.parent/'r115'
sys.path.insert(0,str(R/'art/cataphract/review/relaxed_idle_r109'))
import native as n
read=n.read
def opened(path,digest=None):
    if digest:assert n.sha(path)==digest,(str(path),'source hash')
    bpy.ops.wm.open_mainfile(filepath=str(path));bpy.context.scene.frame_set(0);bpy.context.view_layer.update()
def parts():return {role:next(o for o in bpy.context.scene.objects if not o.hide_render and o.name.endswith('Full_Original_'+role)) for role in ['Torso','boots']}
def weights(o,rig):return [{o.vertex_groups[g.group].name:float(g.weight) for g in v.groups if o.vertex_groups[g.group].name in rig.data.bones} for v in o.data.vertices]
def coord(o):return np.array([v.co[:] for v in o.data.vertices],np.float32)
def topo(o):return n.c.digest({'p':[list(p.vertices) for p in o.data.polygons],'uv':{u.name:[list(v.uv) for v in u.data] for u in o.data.uv_layers}})
def references():
    inp=read(P/'inputs.json');base=read(P/'downward_current/preflight.json')['forward_original'];appr=read(P/'clasp_seating/candidate_receipt.json')
    opened(R/base['scene'],base['sha256']);rig=bpy.data.objects['Shared_Humanoid_CC0_Rig']
    old={k:{'co':coord(o),'weights':weights(o,rig),'topo':topo(o)} for k,o in parts().items()}
    opened(R/appr['scene'],appr['scene_sha256']);rig=bpy.data.objects['Shared_Humanoid_CC0_Rig']
    new={k:{'co':coord(o),'weights':weights(o,rig),'topo':topo(o)} for k,o in parts().items()}
    helmet=next(o for o in bpy.context.scene.objects if not o.hide_render and o.name.endswith('Cataphract_Helmet'))
    result={'old':old,'new':new,'helmet_source':R/appr['scene'],'helmet_materials':[m.name for m in helmet.data.materials],
        'finger_co':n.c.digest(coord(bpy.data.objects['Cataphract_Varangian_Gloved_Hands_R2']).tolist())}
    fit=read(P/'clasp_seating/surface_fit.json');normal=read(P/'clasp_seating/fit_probe.json')['candidates'][0]
    ids=np.array([b['vertices'] for b in fit['bindings']]);bar=np.array([b['barycentric'] for b in fit['bindings']]);q,_=n.gk.world_mesh(parts()['Torso'])
    anchors=np.einsum('ij,ijk->ik',bar,q[ids]);result['clasp']={'ids':ids,'bar':bar,'reference':anchors-anchors.mean(0),'normal':np.array(normal['normal']),'basis':np.array(normal['basis'])}
    rest=next(x for x in inp['actions'] if x['action']=='rest');opened(R/rest['scene'],rest['sha256'])
    rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];bone=rig.matrix_world@rig.pose.bones['lowerarm_l'].matrix
    names=['R97_R72_10_00','R97_R72_10_01',*read(R/'art/cataphract/review/variant_fit_finish_r114/fit_receipt.json')['round_mount']['new_supports']]
    result['shield_source']=R/rest['scene'];result['shield_relative']={name:bone.inverted()@bpy.data.objects[name].matrix_world for name in names}
    result['new5']={k:coord(o) for k,o in parts().items()}
    hand=bpy.data.objects['Cataphract_Varangian_Gloved_Hands_R2'];group=hand.vertex_groups['Varangian_Armour_Shown'];result['visibility']={v.index:next((g.weight for g in v.groups if g.group==group.index),None) for v in hand.data.vertices}
    opened(R/base['scene'],base['sha256']);result['old5']={}
    left=read(R/'art/cataphract/review/variant_fit_finish_r114/fit_receipt.json');right=read(R/'art/cataphract/review/wrist_connection_r111/_work/reference_patch.json')
    result['patch5']={}
    for role in ['Torso','boots']:
        lp=next(v for k,v in left['parts'].items() if k.endswith(role));rp=next(v for k,v in right['parts'].items() if k.endswith(role))
        result['patch5'][role]=[(lp['changed_vertex_ids'],lp['original'],lp['final']),(rp['changed_vertex_ids'],rp['original_positions'],rp['final_positions'])]
    lance=next(x for x in inp['actions'] if x['action']=='lance_walk');opened(R/lance['scene'],lance['sha256']);rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];o=bpy.data.objects['Cataphract_Lance']
    result['lance_source']=R/lance['scene'];result['lance_relative']=(rig.matrix_world@rig.pose.bones['hand_r'].matrix).inverted()@o.matrix_world
    return result
def prepare(item,refs,lance=False):
    opened(R/item['scene'],item['sha256']);s=bpy.context.scene;rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];hand=bpy.data.objects['Cataphract_Varangian_Gloved_Hands_R2']
    original_actions={a.name:n.action_hash(a) for a in bpy.data.actions};finger=n.c.digest(coord(hand).tolist());assert finger==refs['finger_co']
    original_hand_weights=weights(hand,rig)
    pre=next(x for x in read(P/'fit_transfer_preflight.json')['actions'] if x['action']==item['original_action'])
    changed=[]
    for role,o in parts().items():
        q=coord(o)
        if item.get('current_fit'):continue
        if pre['compatible']:
            for ids,old,final in refs['patch5'][role]:
                old=np.array(old,np.float32);final=np.array(final,np.float32);v=q[ids]
                assert np.max(np.minimum(np.max(np.abs(v-old),axis=1),np.max(np.abs(v-final),axis=1)))<2e-7,(item['action'],role,'patch source mismatch')
                for i,p in zip(ids,final):o.data.vertices[i].co=p
        else:
            old,new=refs['old'][role],refs['new'][role]
            assert topo(o)==old['topo']==new['topo'] and np.array_equal(q,old['co']),(item['action'],role,'exact geometry compatibility')
            actual=weights(o,rig);assert n.c.digest(actual)==n.c.digest(old['weights']),(item['action'],role,'exact skin compatibility')
            ids=np.flatnonzero(np.any(old['co']!=new['co'],axis=1))
            for i in ids:o.data.vertices[int(i)].co=new['co'][i]
            for i,(a,b) in enumerate(zip(old['weights'],new['weights'])):
                if a==b:continue
                for name in a:o.vertex_groups[name].remove([i])
                for name,value in b.items():o.vertex_groups[name].add([i],value,'REPLACE')
        o.data.update();changed.append(o.name)
    group=hand.vertex_groups['Varangian_Armour_Shown']
    for i,value in refs['visibility'].items():
        if value is None:group.remove([i])
        else:group.add([i],value,'REPLACE')
    assert weights(hand,rig)==original_hand_weights and n.c.digest(coord(hand).tolist())==finger
    helmet=next(o for o in s.objects if not o.hide_render and o.name.endswith('Cataphract_Helmet'))
    if (R/item['scene']).resolve()==refs['helmet_source'].resolve():
        # Blender4.4 can AV in BKE_blendfile_link when appending the currently
        # open file. This source already owns the exact approved materials.
        assert [m.name for m in helmet.data.materials]==refs['helmet_materials']
    else:
        with bpy.data.libraries.load(str(refs['helmet_source']),link=False) as (a,b):b.materials=refs['helmet_materials']
        for i,m in enumerate(b.materials):helmet.data.materials[i]=m
    dynamic=[]
    torso=parts()['Torso'];brooch=next(o for o in s.objects if not o.hide_render and o.name.endswith('Cloak_Brooch'))
    if 'death' not in item['action']:
        for o in s.objects:
            if o.type in ['MESH','CURVE'] and (o.name.startswith('R100_Shield_') or any(o.name.startswith(p) for p in ['R77_10_','R78_10_','R79_10_','R97_R72_10_','Cataphract_Round_flower_border_','R114_Round_'])):o.hide_render=True
        names=list(refs['shield_relative'])
        if (R/item['scene']).resolve()==refs['shield_source'].resolve():
            objects=[bpy.data.objects[name].copy() for name in names]
            for o in objects:o.data=o.data.copy()
        else:
            with bpy.data.libraries.load(str(refs['shield_source']),link=False) as (a,b):b.objects=names.copy()
            objects=b.objects
        for name,o in zip(names,objects):
            assert not list(o.modifiers),('Unexpected shield modifier',name)
            o.parent=None;o.animation_data_clear();s.collection.objects.link(o);o.hide_render=False;o.hide_set(False)
            dynamic.append((o,'lowerarm_l',refs['shield_relative'][name]))
    if lance and item['original_action'] in ['canter','rest','rare_rest']:
        bpy.data.objects['Cataphract_Mace'].hide_render=True
        with bpy.data.libraries.load(str(refs['lance_source']),link=False) as (a,b):b.objects=['Cataphract_Lance']
        o=b.objects[0];o.parent=None;o.animation_data_clear();s.collection.objects.link(o);o.hide_render=False;o.hide_set(False)
        dynamic.append((o,'hand_r',refs['lance_relative']))
    def update(frame):
        s.frame_set(int(frame),subframe=float(frame%1));bpy.context.view_layer.update()
        for o,bone,relative in dynamic:o.matrix_world=rig.matrix_world@rig.pose.bones[bone].matrix@relative
        if not item.get('current_fit'):
            data=refs['clasp'];q,_=n.gk.world_mesh(torso)
            anchors=np.einsum('ij,ijk->ik',data['bar'],q[data['ids']]);target=anchors-anchors.mean(0)
            u,_,vh=np.linalg.svd(data['reference'].T@target);rot=vh.T@u.T
            if np.linalg.det(rot)<0:vh[-1]*=-1;rot=vh.T@u.T
            _,_,vh=np.linalg.svd(target);normal=vh[-1].copy();normal*=1 if normal@(rot@data['normal'])>0 else -1
            axis=rot@data['basis'][:,0];axis-=normal*(axis@normal);axis/=np.linalg.norm(axis)
            basis=np.column_stack([axis,np.cross(normal,axis),normal]);center=anchors[0]+normal*(float(((anchors-anchors[0])@normal).max())+.0015+.002+.002)
            world=np.eye(4);world[:3,:3]=basis;world[:3,2]/=3;world[:3,3]=center;brooch.matrix_world=Matrix(world)
        bpy.context.view_layer.update()
    update(item['start'])
    return update,original_actions,finger,changed
