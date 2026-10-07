"""Verify an existing blood-free copy, using bulk RNA reads and six body poses."""
import array
import hashlib
import json
import os
import sys
import time
from pathlib import Path
import bpy

HERE = Path(__file__).resolve().parent
args = sys.argv[sys.argv.index('--')+1:]
kit = args[0] if args else 'sword'
assert kit in ('sword', 'javelin3')
source_round = 'death_melee_r98' if kit == 'sword' else 'death_melee_r99'
source = json.loads((HERE.parent / source_round / 'manifest.json').read_text())
approval = json.loads((HERE.parent / source_round / 'approval.json').read_text())
source_path = Path(source['scene'])
work = Path(os.environ.get('BYZANTINE_ART_WORK', 'D:/Codex-art-work/shcde-byzantine-mod'))
dest = work / 'vanguard-disease-death-r100' / kit / 'vanguard_disease_death_r100.blend'
assert hashlib.sha256(source_path.read_bytes()).hexdigest() == source['sha256'] == approval['scene_sha256']
blood_name = source['blood'] if isinstance(source['blood'], str) else source['blood']['object']
if isinstance(source['blood'], str) and kit == 'javelin3':
    inherited = json.loads((HERE.parent/'death_melee_r98/manifest.json').read_text())
    assert source['source_sha256'] == inherited['sha256']
    blood_name = inherited['blood']['object']
assert dest.exists()

def capture(path):
    start = time.monotonic()
    bpy.ops.wm.open_mainfile(filepath=str(path))
    h = hashlib.sha256()
    def add(v): h.update(repr(v).encode()); h.update(b'\n')
    def bulk(seq, attr, count):
        values = array.array('f', [0.0]) * count
        seq.foreach_get(attr, values)
        h.update(values.tobytes())
    for a in sorted(bpy.data.actions, key=lambda v: v.name):
        add((a.name, a.use_fake_user))
        for f in a.fcurves:
            add((f.data_path, f.array_index, f.extrapolation, len(f.keyframe_points)))
            for attr in ('co', 'handle_left', 'handle_right'):
                bulk(f.keyframe_points, attr, len(f.keyframe_points) * 2)
            add([(k.interpolation, k.easing, k.handle_left_type, k.handle_right_type)
                 for k in f.keyframe_points])
    print('## R100 curves checked', path.name, round(time.monotonic()-start, 1), flush=True)
    for o in sorted(bpy.data.objects, key=lambda v: v.name):
        add((o.name, o.type, o.data.name if o.data else None,
             o.parent.name if o.parent else None, o.parent_type, o.parent_bone,
             tuple(tuple(r) for r in o.matrix_parent_inverse), o.rotation_mode,
             [(m.name, m.type, m.show_viewport, m.show_render) for m in o.modifiers],
             [(c.name, c.type, c.influence, c.mute) for c in o.constraints],
             o.animation_data.action.name if o.animation_data and o.animation_data.action else None))
        if o.name != blood_name: add((o.hide_render, o.hide_viewport, o.hide_get()))
        if o.type == 'MESH':
            add([m.name if m else None for m in o.data.materials])
            bulk(o.data.vertices, 'co', len(o.data.vertices)*3)
            for v in o.data.vertices: add([(g.group, g.weight) for g in v.groups])
            for p in o.data.polygons: add((tuple(p.vertices), p.material_index, p.use_smooth))
            for uv in o.data.uv_layers:
                add(uv.name); bulk(uv.data, 'uv', len(uv.data)*2)
        if o.type == 'ARMATURE':
            for b in o.data.bones:
                add((b.name, b.parent.name if b.parent else None,
                     tuple(tuple(r) for r in b.matrix_local), b.use_deform))
    for m in sorted(bpy.data.materials, key=lambda v: v.name):
        add((m.name, tuple(m.diffuse_color), m.metallic, m.roughness, m.use_nodes))
        if m.node_tree:
            for n in m.node_tree.nodes:
                add((n.name, n.bl_idname))
                for socket in n.inputs:
                    if hasattr(socket, 'default_value'):
                        value = socket.default_value
                        if not isinstance(value, (str, int, float, bool)):
                            try: value = tuple(value)
                            except TypeError: value = str(value)
                        add((socket.name, value))
                if n.type == 'TEX_IMAGE': add(n.image.name if n.image else None)
            add([(l.from_node.name, l.from_socket.name, l.to_node.name, l.to_socket.name)
                 for l in m.node_tree.links])
    unused_images=[]
    for im in sorted(bpy.data.images, key=lambda v: v.name):
        if im.name != 'Render Result' and not (im.users or im.use_fake_user):
            unused_images.append(im.name)
        elif im.name != 'Render Result':
            add((im.name, bpy.path.abspath(im.filepath) if im.filepath else '',
                 tuple(im.size), im.colorspace_settings.name))
    print('## R100 unused image datablocks excluded', unused_images, flush=True)
    print('## R100 assets checked', path.name, round(time.monotonic()-start, 1), flush=True)
    poses = {}
    scene = bpy.context.scene
    for t in (0, 7, 15, 27, 60, 82):
        scene.frame_set(t); bpy.context.view_layer.update()
        matrices = {}
        for o in bpy.data.objects:
            if (o.type == 'MESH' and not o.hide_render) or o.name == source['rig']:
                matrices[o.name] = [list(r) for r in o.matrix_world]
            if o.name == source['rig']:
                for b in o.pose.bones: matrices[o.name+'/'+b.name] = [list(r) for r in b.matrix]
        matrices.pop(blood_name, None)
        poses[t] = matrices
        print('## R100 sampled', path.name, t, round(time.monotonic()-start, 1), flush=True)
    return h.hexdigest(), poses, bpy.data.objects[blood_name].hide_render, unused_images

before, poses_before, source_hidden, source_unused_images = capture(source_path)
after, poses_after, hidden, copy_unused_images = capture(dest)
assert before == after, (before, after)
assert poses_before == poses_after, 'Sampled body/equipment pose changed'
assert hidden and not source_hidden
assert hashlib.sha256(source_path.read_bytes()).hexdigest() == source['sha256']
manifest = dict(scene=str(dest), sha256=hashlib.sha256(dest.read_bytes()).hexdigest(),
                rig=source['rig'], action=source['action'], kit=source['kit'],
                source_scene=str(source_path), source_sha256=source['sha256'],
                source_manifest=f'../{source_round}/manifest.json',
                source_approval=f'../{source_round}/approval.json',
                native_phase_source_frames=source['native_phase_source_frames'],
                raw_render_root=str(dest.parent), hidden_blood_object=blood_name,
                preservation_digest_before=before, preservation_digest_after=after,
                sampled_poses=[0,7,15,27,60,82], sampled_pose_max_error=0,
                unused_image_datablocks_excluded=dict(source=source_unused_images,copy=copy_unused_images),
                method='Approved complete fall unchanged; hide blood object in derived scene only.',
                check_scope='Bulk exact curves/handles/interpolation for all actions; mesh/UV/weights, material-node inputs/links, hierarchy/rest bones and used image references. Zero-user images without fake users can disappear during normal Blender save and are logged separately. Exact visible-object and review-bone matrices at six frames. Modifier/constraint types and visibility, not all parameter graphs. No new collision/anatomical certificate.',
                initial_audit='Sword-kit initial per-key/full-object audit timed out; bulk independent verifier is used for both kits.',
                source_scene_unchanged=True,
                status=f'PROPOSED; blood-free {kit} disease variant pending author review; no export or install.')
for name in ([f'manifest_{kit}.json'] + (['manifest.json'] if kit == 'sword' else [])):
    (HERE/name).write_text(json.dumps(manifest,indent=2)+'\n')
print('## R100 blood-free copy independently verified', manifest['sha256'], flush=True)

