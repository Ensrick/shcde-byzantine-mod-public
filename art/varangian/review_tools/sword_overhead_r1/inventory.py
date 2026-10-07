import bpy, json
from pathlib import Path
ROOT = Path(__file__).absolute().parents[4]
OUT = ROOT / 'art/varangian/review/sword_overhead_r1'
paths = {
    'donor': ROOT / 'art/vanguard/animation_review/elbow_open_r53/vanguard_elbow_open_r53.blend',
    'target': ROOT / 'art/varangian/review/onehand_walk_r2/Varangian_OneHand_Walk_R2_sword.blend',
    'rest': ROOT / 'art/varangian/composite_review/gold_trim_candidate/helmet_bright_r2/varangian_gold_trim_helmet_r2_rest_still.blend',
}
records = {}
for label, path in paths.items():
    bpy.ops.wm.open_mainfile(filepath=str(path), load_ui=False)
    sc=bpy.context.scene; sc.frame_set(sc.frame_start)
    records[label]={'frames':[sc.frame_start,sc.frame_end], 'fps':sc.render.fps,
      'rigs':[{ 'name':o.name, 'matrix':[list(r) for r in o.matrix_world],
                'action':o.animation_data.action.name if o.animation_data and o.animation_data.action else None,
                'bones':[{ 'name':b.name,'parent':b.parent.name if b.parent else None,
                 'rest':[list(r) for r in b.bone.matrix_local], 'mode':b.rotation_mode,
                 'constraints':[{ 'name':c.name,'type':c.type,'mute':c.mute } for c in b.constraints] } for b in o.pose.bones] }
              for o in sc.objects if o.type=='ARMATURE'],
      'objects':[{ 'name':o.name,'type':o.type,'parent':o.parent.name if o.parent else None,
                  'parent_bone':o.parent_bone,'visible':not o.hide_render,
                  'modifiers':[(m.name,m.type) for m in o.modifiers],
                  'action':o.animation_data.action.name if o.animation_data and o.animation_data.action else None,
                  'shape_action':o.data.shape_keys.animation_data.action.name if o.type=='MESH' and o.data.shape_keys and o.data.shape_keys.animation_data and o.data.shape_keys.animation_data.action else None }
                 for o in sc.objects], 'actions':[a.name for a in bpy.data.actions]}
(OUT/'inventory.json').write_text(json.dumps(records,indent=2))
print('INVENTORY_READY',flush=True)
