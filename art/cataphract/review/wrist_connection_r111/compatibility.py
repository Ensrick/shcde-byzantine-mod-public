"""Require complete shared geometry, UV and native deform-bind provenance."""
from pathlib import Path
import bpy,sys,numpy as np,json
H=Path(__file__).resolve().parent;R=H.parents[3];W=H/'_work'
sys.path.insert(0,str(H.parent/'relaxed_idle_r109'));import native as n
rec=n.read(H/'source_inventory.json');patch=n.read(W/'reference_patch.json')
hand='Cataphract_Varangian_Gloved_Hands_R2';mapping=rec['mapping']

def capture(ob,reverse=None):
    raw=np.array([v.co[:] for v in ob.data.vertices],np.float32)
    if reverse:
        raw[np.array(reverse['changed_vertex_ids'])]=np.array(reverse['original_positions'],np.float32)
    topo={'edges':[list(e.vertices) for e in ob.data.edges],
          'loops':[p.vertex_index for p in ob.data.loops],
          'faces':[(p.loop_start,p.loop_total,p.material_index) for p in ob.data.polygons],
          'uv':{u.name:[list(x.uv) for x in u.data] for u in ob.data.uv_layers}}
    arm=next(m.object for m in ob.modifiers if m.type=='ARMATURE')
    groups={g.index:g.name for g in ob.vertex_groups}
    weights=[[(groups[g.group],g.weight) for g in v.groups if groups[g.group] in arm.data.bones and arm.data.bones[groups[g.group]].use_deform] for v in ob.data.vertices]
    used={name for row in weights for name,_ in row}
    binds={name:n.c.matrix(arm.data.bones[name].matrix_local) for name in sorted(used)}
    return {'raw_sha256':n.c.digest(raw.tolist()),'topology_uv_sha256':n.c.digest(topo),
            'deform_weights_sha256':n.c.digest(weights),'native_rest_bind_sha256':n.c.digest(binds),
            'vertex_count':len(raw),'actual_deform_bones':sorted(used)}

p=Path(rec['reference_approved_scene']);assert n.sha(p)==rec['reference_approved_scene_sha256']
bpy.ops.wm.open_mainfile(filepath=str(p));bpy.context.scene.frame_set(1);bpy.context.view_layer.update()
donors={dst:capture(bpy.data.objects[src],patch['parts'][src]) for src,dst in mapping.items()}
donors[hand]=capture(bpy.data.objects[hand])
assert n.sha(R/rec['source'])==rec['source_sha256'];bpy.ops.wm.open_mainfile(filepath=str(R/rec['source']))
bpy.context.scene.frame_set(0);bpy.context.view_layer.update()
actual={name:capture(bpy.data.objects[name]) for name in donors}
differences={name:[k for k,value in ref.items() if actual[name][k]!=value] for name,ref in donors.items()}
out={'approved_reference_sha256':rec['reference_approved_scene_sha256'],'source_sha256':rec['source_sha256'],
     'donor_original_sources':donors,'actual_cataphract_sources':actual,'differences':differences,
     'complete_shared_source_match':not any(differences.values()),
     'limits':'Complete raw geometry/topology/UV/native deform-weight/rest-bind compatibility. Actual cuff fit in the current pose and full action is a separate gate.'}
(H/'source_compatibility.json').write_text(json.dumps(out,indent=2)+'\n',encoding='utf8')
print('## R111 actual complete shared-source differences',json.dumps(differences),flush=True)
assert out['complete_shared_source_match'],'Native fitting transfer refused: source topology/UV/weights/bind mismatch'
