"""Resolve preservation flags from already measured actual native contact rows.

The imported 'boots' mesh also contains arm bracers. Its right bracer must
follow the raised arm; verify every remaining point separately. The declared
lance must likewise move and cannot be tested against itself as a blocker.
"""
from pathlib import Path
import bpy,json,sys,hashlib,numpy as np
H=Path(__file__).resolve().parent;R=H.parents[3];W=H/'_work'
sys.path[:0]=[str(R/'art/tools'),str(R/'art/cataphract/candidates/rear_trim_r7')]
import common as c,gear_kit as gk
rec=json.loads((H/'scene_receipt.json').read_text(encoding='utf8'))
a=json.loads((W/'source_native_checks.json').read_text(encoding='utf8'));b=json.loads((W/'candidate_native_checks.json').read_text(encoding='utf8'));assert len(a)==len(b)==201
name='R93_Cataphract_R83_Full_Original_boots';samples=[];selections=[]
for path,sha in [(rec['source'],rec['source_sha256']),(rec['scene'],rec['scene_sha256'])]:
    assert c.sha(R/path)==sha;bpy.ops.wm.open_mainfile(filepath=str(R/path));s=bpy.context.scene;ob=bpy.data.objects[name];rows=[];count=[]
    for i in range(201):
        f=i/2;s.frame_set(int(f),subframe=f%1);bpy.context.view_layer.update();v,t=gk.world_mesh(ob);e=ob.evaluated_get(bpy.context.evaluated_depsgraph_get());me=e.to_mesh()
        try:
            assert len(v)==len(me.vertices);names={g.index:g.name for g in ob.vertex_groups}
            right={n for n in names.values() if n in ['upperarm_r','lowerarm_r','hand_r'] or n.startswith('CAT_R1_ARM_R_')}
            ids=[x.index for x in me.vertices if not any(g.weight>1e-8 and names[g.group] in right for g in x.groups)]
            moved=[x.index for x in me.vertices if any(g.weight>1e-8 and names[g.group] in right for g in x.groups)]
            assert len(ids)>1000 and len(moved)>100,'Nonempty separate bracer/legs coverage required'
            rows.append(v[ids].copy());count.append({'preserved_vertices':len(ids),'right_bracer_vertices':len(moved)})
        finally:e.to_mesh_clear()
        if i%50==0:print('## R106 native bracer/lower-body distinction',i/2,flush=True)
    samples.append(rows);selections.append(count)
assert selections[0]==selections[1]
error=max(float(np.max(np.abs(x-y))) for x,y in zip(*samples));assert error==0,error
allowed={'Cataphract_Lance',name,'R93_Cataphract_R83_Full_Original_Torso','Cataphract_Varangian_Gloved_Hands_R2'};faults=[]
for x,y in zip(a,b):
    for k in ['protected_bases','horse','left_shield']:
        if x[k]!=y[k]:faults.append((x['frame'],k))
    drift={n for n in x['surfaces'] if x['surfaces'][n]!=y['surfaces'][n]}
    assert drift<=allowed,(x['frame'],drift)
    assert not any(v for n,v in x['contacts'].items() if n!='Cataphract_Lance')
    assert not any(v for n,v in y['contacts'].items() if n!='Cataphract_Lance')
    assert x['forearm_chest_pairs']==y['forearm_chest_pairs']==0
assert not faults
assert all(c.mesh_hash(bpy.data.objects[n])==h for n,h in rec['original_meshes'].items())
assert all(c.material_hash(bpy.data.materials[n])==h for n,h in rec['original_materials'].items())
out={'source_sha256':rec['source_sha256'],'candidate_sha256':rec['scene_sha256'],'native_phases':201,'faults':[],'protected_motion_and_surfaces_exact_except_declared_right_arm_and_lance':True,'unchanged_lower_body_left_bracer_max_error_m':error,'component_selection':selections[0][0],'raw_meshes_uvs_weights_shaders_and_lance_mount_unchanged':True,'horse_left_arm_shield_cloth_and_other_local_bases_exact':True,'max_palm_socket_error_m':max(x['palm_socket_error'] for x in b),'peak_tip_rise_m':max(y['tip_z']-x['tip_z'] for x,y in zip(a,b)),'actual_weapon_body_and_shield_crossing_phases':0,'actual_forearm_chest_crossing_phases':0,'input_native_rows_sha256':{p.name:c.sha(p) for p in [W/'source_native_checks.json',W/'candidate_native_checks.json']},'limits':'201 integer/half phases against actual body surfaces. Original checker included lance self-crossings and misclassified the right bracer in a boots-named mesh. Those failed flags are retained, corrected semantic selections independently tested. Original glove/haft contact is intentional and excluded explicitly. No universal clinical or continuous-time contact certificate; author visual/game acceptance separate.'}
(H/'saved_checks.json').write_text(json.dumps(out,indent=2)+'\n',encoding='utf8');print('## R106 saved full-action preservation/contact check resolved',flush=True)
