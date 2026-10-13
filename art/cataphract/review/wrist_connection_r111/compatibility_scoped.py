"""Match the actual right fitting region; never import donor weights or rigs."""
from pathlib import Path
import bpy,sys,json,numpy as np
H=Path(__file__).resolve().parent;R=H.parents[3];W=H/'_work'
sys.path.insert(0,str(H.parent/'relaxed_idle_r109'));import native as n
rec=n.read(H/'source_inventory.json');patch=n.read(W/'reference_patch.json');bilateral=n.read(H/'source_compatibility.json')
hand='Cataphract_Varangian_Gloved_Hands_R2'
for name in rec['mapping'].values():assert not bilateral['differences'][name]
for key in ['raw_sha256','topology_uv_sha256','vertex_count']:
    assert bilateral['donor_original_sources'][hand][key]==bilateral['actual_cataphract_sources'][hand][key],key

def right(ob):
    rig=next(m.object for m in ob.modifiers if m.type=='ARMATURE');groups={g.index:g.name for g in ob.vertex_groups}
    native={'lowerarm_r','hand_r','CAT_R1_ARM_R_Twist'}|{x.name for x in rig.data.bones['hand_r'].children_recursive}
    selected=[v.index for v in ob.data.vertices if sum(g.weight for g in v.groups if groups[g.group] in native)>.65]
    assert set(patch['restored_mask_vertices'])<=set(selected), 'Restore entries must belong to actual right wrist/hand'
    weights=[[(groups[g.group],g.weight) for g in ob.data.vertices[i].groups
              if groups[g.group] in rig.data.bones and rig.data.bones[groups[g.group]].use_deform] for i in selected]
    used={name for row in weights for name,_ in row}
    binds={name:n.c.matrix(rig.data.bones[name].matrix_local) for name in sorted(used)}
    return {'selected_right_vertices':selected,'weights_sha256':n.c.digest(weights),
            'rest_bind_sha256':n.c.digest(binds),'actual_deform_bones':sorted(used)}

p=Path(rec['reference_approved_scene']);assert n.sha(p)==rec['reference_approved_scene_sha256']
bpy.ops.wm.open_mainfile(filepath=str(p));donor=right(bpy.data.objects[hand])
assert n.sha(R/rec['source'])==rec['source_sha256'];bpy.ops.wm.open_mainfile(filepath=str(R/rec['source']));actual=right(bpy.data.objects[hand])
differences=[k for k,value in donor.items() if actual[k]!=value]
report={'source_sha256':rec['source_sha256'],'reference_scene_sha256':rec['reference_approved_scene_sha256'],
        'original_bilateral_guard':'source_compatibility.json','bilateral_reason':'Mameluke left-only MAM_R19_ARM_L_Twist changes whole-hand weight/rest signatures. No donor rig/weights or left-region data are transferred.',
        'hand_raw_geometry_topology_UV_identical':True,'both_cuffs_complete_original_sources_identical':True,
        'reference_right_region':donor,'actual_right_region':actual,'right_region_differences':differences,
        'scoped_transfer_compatible':not differences,
        'allowed':'Only80 original right wrist visibility weights and134/190 matched existing right cuff coordinates. Every source deform weight, joint, fist coordinate, UV and other vertex remains protected.'}
(H/'right_source_compatibility.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf8')
print('## R111 source-specific right wrist compatibility',len(actual['selected_right_vertices']),differences,flush=True)
assert report['scoped_transfer_compatible'],'Right fitting transfer refused: actual right native bind mismatch'
