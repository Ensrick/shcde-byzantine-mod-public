"""Locate the actual haft surfaces; material names are not contact labels."""
import bpy,json,sys
from pathlib import Path
from mathutils import Vector
HERE=Path(__file__).resolve().parent;REPO=HERE.parents[3]
sys.path.insert(0,str(REPO/'art/tools'));import anim_cookbook as ac
m=json.loads((HERE/'manifest.json').read_text());rig=bpy.data.objects[m['rig']];ac.play(rig,bpy.data.actions[m['action']]);bpy.context.scene.frame_set(1);bpy.context.view_layer.update();hand=rig.matrix_world@rig.pose.bones['hand_l'].matrix;rows={}
for n,e in m['changes'].items():
 o=bpy.data.objects[n];target=o.matrix_world.inverted()@(hand@Vector(e['target_in_original_hand']));materials={}
 for i,mat in enumerate(o.data.materials):
  ids={v for p in o.data.polygons if p.material_index==i for v in p.vertices}
  if ids:materials[mat.name]={'index':i,'vertex_count':len(ids),'z':[min(o.data.vertices[v].co.z for v in ids),max(o.data.vertices[v].co.z for v in ids)]}
 rows[n]={'target_local':list(target),'materials':materials}
(HERE/'grip_section_probe.json').write_text(json.dumps(rows,indent=2)+'\n');print('## actual contact surfaces',rows,flush=True)
