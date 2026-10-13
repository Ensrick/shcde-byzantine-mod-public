"""Read actual source and fitted actor arm controls, without scene saves."""
from pathlib import Path
import json,hashlib
import bpy
H=Path(__file__).resolve().parent
I=json.loads((H/'intake.json').read_text(encoding='utf-8'))
rows=[]
for role,path,name in [('source',I['motion']['scene'],'Shared_Humanoid_CC0_Rig'),('scale',I['appearance'],'Mameluke_R92_Cataphract_Assembly_Rig')]:
    before=hashlib.sha256(Path(path).read_bytes()).hexdigest()
    bpy.ops.wm.open_mainfile(filepath=path);bpy.context.scene.frame_set(1);bpy.context.view_layer.update()
    rig=bpy.data.objects[name]
    bones={b.name:{'parent':b.parent.name if b.parent else None,'rest':[list(v) for v in b.bone.matrix_local],'basis':[list(v) for v in b.matrix_basis],'pose':[list(v) for v in b.matrix],'rotation_mode':b.rotation_mode,'euler':list(b.rotation_euler),'constraints':[{'name':c.name,'type':c.type,'muted':c.mute,'influence':c.influence,'settings':{k:getattr(c,k) for k in ['min_x','min_y','min_z','max_x','max_y','max_z','owner_space','subtarget'] if hasattr(c,k)}} for c in b.constraints]} for b in rig.pose.bones if any(v in b.name for v in ['ARM_L_','ARM_R_','upperarm_','lowerarm_','hand_','clavicle_'])}
    props={k:rig[k] for k in rig.keys() if isinstance(rig[k],(str,bool,int,float))}
    rows.append({'role':role,'scene_sha256':before,'rig':name,'bones':bones,'properties':props})
    assert hashlib.sha256(Path(path).read_bytes()).hexdigest()==before
    print(role,'controls',[n for n in bones if 'ARM_' in n],flush=True)
(H/'control_inventory.json').write_text(json.dumps(rows,indent=2),encoding='utf-8')
print('Read-only native source/scale control inventory complete',flush=True)
