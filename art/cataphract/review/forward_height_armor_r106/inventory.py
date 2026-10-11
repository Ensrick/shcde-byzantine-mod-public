from pathlib import Path
import bpy,sys,json,numpy as np
H=Path(__file__).resolve().parent;R=H.parents[3]
sys.path[:0]=[str(R/'art/tools'),str(R/'art/cataphract/candidates/rear_trim_r7')]
import common as c,gear_kit as gk
case=json.loads((H/'case.json').read_text(encoding='utf8'));p=R/case['source'];assert c.sha(p)==case['source_sha256']
bpy.ops.wm.open_mainfile(filepath=str(p));s=bpy.context.scene;rig=bpy.data.objects['Shared_Humanoid_CC0_Rig']
setup=json.loads(rig['cataphract_arm_guard_setup'])
out={'guard_setup':setup,'action':rig.animation_data.action.name,'visible':[], 'hidden_lamellar':[], 'poses':[],'helmet_materials':[]}
for ob in s.objects:
    if ob.type=='MESH':
        row={'name':ob.name,'materials':[m.name for m in ob.data.materials],'visible':not ob.hide_render,'vertices':len(ob.data.vertices),'modifiers':[(m.name,m.type,m.show_viewport,m.show_render) for m in ob.modifiers]}
        if not ob.hide_render:out['visible'].append(row)
        if 'Varangian' in ob.name or ob.name in ['Cataphract_Helmet']:out['hidden_lamellar'].append(row)
for f in [0,12,20,30,40,50,65,80,100]:
    s.frame_set(f);bpy.context.view_layer.update();lance=bpy.data.objects['Cataphract_Lance']
    out['poses'].append({'f':f,'controls':{k:{'name':n,'rotation_euler_deg':np.degrees(rig.pose.bones[n].rotation_euler).tolist(),'parent':rig.pose.bones[n].parent.name if rig.pose.bones[n].parent else None} for k,n in setup['controls'].items()},'joints':{n:list(rig.matrix_world@rig.pose.bones[n].head) for n in ['upperarm_r','lowerarm_r','hand_r']},'shaft':[(lance.matrix_world@__import__('mathutils').Vector((0,0,z)))[:] for z in [0,1.375,3.3]]})
for ob in s.objects:
    if ob.type=='MESH' and 'Helmet' in ob.name and not ob.hide_render:
        for m in ob.data.materials:
            out['helmet_materials'].append({'object':ob.name,'material':m.name,'hash':c.material_hash(m),'nodes':[{'name':n.name,'type':n.type,'image':getattr(getattr(n,'image',None),'name',None)} for n in m.node_tree.nodes],'links':[(l.from_node.name,l.from_socket.name,l.to_node.name,l.to_socket.name) for l in m.node_tree.links]})
(H/'inventory.json').write_text(json.dumps(out,indent=2)+'\n',encoding='utf8')
print('## R106 inventory saved',[(x['name'],x['materials']) for x in out['hidden_lamellar']],flush=True)
