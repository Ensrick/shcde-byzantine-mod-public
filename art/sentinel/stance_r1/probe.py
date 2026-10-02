import sys,json,importlib.util
from pathlib import Path
import bpy
from mathutils import Vector
HERE=Path(__file__).resolve().parent
PREVIOUS=HERE.parent/'hoplite_body_candidate'
sys.path.insert(0,str(PREVIOUS))
import common as c,review as r
r.HERE=HERE
(HERE/'out').mkdir(exist_ok=True)
bpy.ops.wm.open_mainfile(filepath=str(c.CANDIDATE))
cfg,cam=r.setup();posing=r.unit.Posing();posing.pose('walk',0,False);r.team(cfg,(.68,.055,.04))
rig=bpy.data.objects[c.RIG];chest=(rig.matrix_world@rig.pose.bones['spine_03'].matrix).inverted()
report={}
for side in 'lr':
    report[side]={n:list(chest@(rig.matrix_world@rig.pose.bones[n+'_'+side].head)) for n in ['upperarm','lowerarm','hand']}
    report[side]['rig_space']={n:list(rig.pose.bones[n+'_'+side].head) for n in ['upperarm','lowerarm','hand']}
bow=bpy.data.objects['Sentinel_Bow_Low_Carry']
report['bow']={'parent':bow.parent.name,'parent_type':bow.parent_type,'bone':bow.parent_bone,'world':list(map(list,bow.matrix_world))}
for label,a in [('front',0),('side',90),('back',180)]:r.render('before_'+label,a)
report['selection']={}
for side,color in [('l',(.02,.7,.9,1)),('r',(.95,.6,.02,1))]:
    mat=bpy.data.materials.new('Arm_'+side+'_diagnostic');mat.use_nodes=True;mat.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value=color
    for name in ['Male_Peasant_Arms','Byzantine_Padded_Sleeve_'+side.upper()]:
        obj=bpy.data.objects[name];groups={g.index:g.name for g in obj.vertex_groups}
        vertices={v.index for v in obj.data.vertices if any(g.weight>.4 and groups[g.group] in ['upperarm_'+side,'lowerarm_'+side,'hand_'+side] for g in v.groups)}
        assert vertices, name
        slot=len(obj.data.materials);obj.data.materials.append(mat)
        selected=[p for p in obj.data.polygons if sum(v in vertices for v in p.vertices)>=len(p.vertices)/2]
        assert selected
        for p in selected:p.material_index=slot
        report['selection'][name+'_'+side]={'vertices':len(vertices),'faces':len(selected)}
for label,a in [('front',0),('side',90),('back',180)]:r.render('selection_'+label,a)
(HERE/'probe.json').write_text(json.dumps(report,indent=2));print('## joints',report,flush=True)
