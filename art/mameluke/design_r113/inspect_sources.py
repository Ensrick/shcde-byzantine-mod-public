from pathlib import Path
import bpy,json,numpy as np,hashlib
H=Path(__file__).resolve().parent;R=Path('C:/Users/danjo/source/repos/shcde-byzantine-mod');O=Path(json.loads((H/'TASK.json').read_text())['output'])
task=json.loads((H/'TASK.json').read_text());out=[]
for row in task['sources']:
    p=R/row['candidate'];bpy.ops.wm.open_mainfile(filepath=str(p));s=bpy.context.scene
    rigs=[o for o in s.objects if o.type=='ARMATURE'];rigs_out=[]
    for rig in rigs:
        poses=[]
        for f in [691,721,746,766,810]:
            s.frame_set(f);bpy.context.view_layer.update()
            poses.append({'frame':f,'matrix_hash':hashlib.sha256(np.asarray([b.matrix for b in rig.pose.bones],dtype='<f4').tobytes()).hexdigest(),'basis_hash':hashlib.sha256(np.asarray([b.matrix_basis for b in rig.pose.bones],dtype='<f4').tobytes()).hexdigest()})
        rigs_out.append({'name':rig.name,'bones':len(rig.data.bones),'action':rig.animation_data.action.name if rig.animation_data and rig.animation_data.action else None,'poses':poses})
    meshes=[]
    for ob in s.objects:
        if ob.type!='MESH' or ob.hide_render:continue
        meshes.append({'name':ob.name,'vertices':len(ob.data.vertices),'parent':ob.parent.name if ob.parent else None,'modifiers':[(m.name,m.type) for m in ob.modifiers],'shape_keys':len(ob.data.shape_keys.key_blocks) if ob.data.shape_keys else 0,'properties':list(ob.keys())})
    out.append({'id':row['id'],'rigs':rigs_out,'meshes':meshes,'scene_properties':{k:str(s[k])[:300] for k in s.keys()}})
(O/'source_inventory.json').write_text(json.dumps(out,indent=2)+'\n');print('## inventory saved',flush=True)
