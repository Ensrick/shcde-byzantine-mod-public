"""Read-only current native action/rig discovery. Never saves the source."""
import bpy, hashlib, json, sys, time
from pathlib import Path

SOURCE=Path('C:/CodexArtBackups/lord-varangian/cape_arms_r38/arm_fit_v2/Lord_R38_Arm_Cloth_Fit.blend')
EXPECTED='33d6584de44f34f1c5f1a95ccf9d529340d73b5240117ac257d48156e84d1c04'
OUT=Path('D:/CodexArtWork/Lord_Remaining_Actions_R39/inventory')

def sha(p): return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def array(x): return list(x)
def matrix(x): return [list(row) for row in x]
def fields(obj):
    result={}
    for p in obj.bl_rna.properties:
        if p.identifier in ('rna_type',):continue
        try:v=getattr(obj,p.identifier)
        except Exception:continue
        if p.type in ('INT','FLOAT','BOOLEAN','STRING','ENUM'):
            result[p.identifier]=list(v) if getattr(p,'is_array',False) else v
        elif p.type=='POINTER': result[p.identifier]=getattr(v,'name',None) if v else None
    return result
def curves(action):
    if getattr(action,'is_action_layered',False):
        return [fc for layer in action.layers for strip in layer.strips for bag in strip.channelbags for fc in bag.fcurves]
    return list(action.fcurves)
def action_record(action):
    return {'name':action.name,'range':list(action.frame_range),'slots':[{'identifier':s.identifier,'target_id_type':s.target_id_type} for s in getattr(action,'slots',[])],
      'curves':[{'path':fc.data_path,'index':fc.array_index,'keys':len(fc.keyframe_points)} for fc in curves(action)]}
def main():
    assert Path(bpy.data.filepath).resolve()==SOURCE.resolve() and sha(SOURCE)==EXPECTED
    assert not (OUT/'INVENTORY.json').exists(),'Existing inventory is immutable'
    scene=bpy.context.scene; scene.frame_set(240); bpy.context.view_layer.update()
    rigs=[]; objects=[]
    for ob in bpy.data.objects:
        r={'name':ob.name,'type':ob.type,'parent':ob.parent.name if ob.parent else None,'parent_type':ob.parent_type,'parent_bone':ob.parent_bone,'matrix_world':matrix(ob.matrix_world),'matrix_basis':matrix(ob.matrix_basis),'matrix_parent_inverse':matrix(ob.matrix_parent_inverse),'location':array(ob.location),'rotation_mode':ob.rotation_mode,'rotation_euler':array(ob.rotation_euler),'rotation_quaternion':array(ob.rotation_quaternion),'scale':array(ob.scale),'hide_render':ob.hide_render,'hide_viewport':ob.hide_viewport,'modifiers':[fields(m) for m in ob.modifiers],'constraints':[fields(c) for c in ob.constraints]}
        if ob.animation_data:
            ad=ob.animation_data;r['action']=ad.action.name if ad.action else None;r['action_slot']=ad.action_slot.identifier if ad.action_slot else None
            r['nla']=[{'name':t.name,'mute':t.mute,'strips':[{'name':s.name,'action':s.action.name if s.action else None,'start':s.frame_start,'end':s.frame_end,'mute':s.mute} for s in t.strips]} for t in ad.nla_tracks]
        if ob.type=='MESH':
            r['vertices']=len(ob.data.vertices);r['polygons']=len(ob.data.polygons);r['materials']=[m.name if m else None for m in ob.data.materials];r['groups']=[g.name for g in ob.vertex_groups]
        if ob.type=='ARMATURE':
            r['bones']=[{'name':b.name,'parent':b.parent.name if b.parent else None,'head':array(b.head_local),'tail':array(b.tail_local),'matrix_local':matrix(b.matrix_local),'use_deform':b.use_deform} for b in ob.data.bones]
            r['pose_bones']=[{'name':b.name,'location':array(b.location),'rotation_mode':b.rotation_mode,'rotation_euler':array(b.rotation_euler),'rotation_quaternion':array(b.rotation_quaternion),'scale':array(b.scale),'matrix':matrix(b.matrix),'matrix_basis':matrix(b.matrix_basis),'constraints':[fields(c) for c in b.constraints],'custom':{k:v for k,v in b.items() if isinstance(v,(str,float,int,bool))}} for b in ob.pose.bones]
            rigs.append(r)
        else:objects.append(r)
    result={'source':SOURCE.as_posix(),'source_sha256':EXPECTED,'frame':scene.frame_current,'fps':scene.render.fps,'fps_base':scene.render.fps_base,'scene_range':[scene.frame_start,scene.frame_end],'rigs':rigs,'objects':objects,'actions':[action_record(a) for a in bpy.data.actions]}
    (OUT/'INVENTORY.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8')
    assert sha(SOURCE)==EXPECTED
    print('CURRENT INVENTORY READY',len(rigs),'rigs',len(objects),'other objects',len(result['actions']),'actions',flush=True)
main()
