import sys,json
from pathlib import Path
HERE=Path(__file__).resolve().parent;sys.path.insert(0,str(HERE))
import head_common as h
import bpy
from mathutils import Vector
rig=h.pose_source();assert h.base.sha(h.SOURCE)==json.loads((HERE/'edit_contract.json').read_text())['source_sha256']
(HERE/'out').mkdir(exist_ok=True);h.render.HERE=HERE;cfg,cam=h.render.setup();posing=h.render.unit.Posing();h.carry.b1.ac.play(rig,bpy.data.actions[h.SOURCE_ACTION]);bpy.context.scene.frame_set(1);posing.show(h.render.unit.LOW);h.render.team(cfg,(.68,.055,.04))
report={'source_sha256':h.base.sha(h.SOURCE),'head_alignment':h.measure(rig),'selection':{}}
mat=bpy.data.materials.new('Head_neck_selection');mat.use_nodes=True;mat.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value=(.05,.8,.22,1)
for o in bpy.data.objects:
    if o.type!='MESH' or o.hide_render or not o.vertex_groups:continue
    names={g.index:g.name for g in o.vertex_groups};ids={v.index for v in o.data.vertices if any(names.get(g.group) in ['Head','neck_01'] and g.weight>.4 for g in v.groups)}
    if not ids:continue
    faces=[p for p in o.data.polygons if sum(v in ids for v in p.vertices)>=len(p.vertices)/2]
    if not faces:continue
    slot=len(o.data.materials);o.data.materials.append(mat)
    for p in faces:p.material_index=slot
    report['selection'][o.name]={'vertices':len(ids),'faces':len(faces)}
assert report['selection']
cam.data.ortho_scale=.9;target=Vector((0,0,1.32));cam.location=(0,-8,1.5);cam.rotation_euler=(target-cam.location).to_track_quat('-Z','Y').to_euler();bpy.context.scene.render.resolution_x=480;bpy.context.scene.render.resolution_y=480
for suffix,a in [('front',0),('side',90),('threequarter',45)]:h.render.render('selection_'+suffix,a)
(HERE/'probe.json').write_text(json.dumps(report,indent=2));print('## head diagnosis',json.dumps(report),flush=True)
