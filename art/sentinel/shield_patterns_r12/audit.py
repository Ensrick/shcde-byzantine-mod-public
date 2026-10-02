"""Compare each saved static material variant against accepted R10."""
import sys,json,hashlib
from pathlib import Path
import bpy
sys.path.insert(0,str(Path(__file__).resolve().parent))
import pattern_common as c

def material(mat):
    return {'diffuse':list(mat.diffuse_color),'nodes':[(n.name,n.type,[(i.name,list(i.default_value) if hasattr(i.default_value,'__len__') else i.default_value) for i in n.inputs if hasattr(i,'default_value')],n.image.name if n.type=='TEX_IMAGE' and n.image else None) for n in mat.node_tree.nodes] if mat.use_nodes else [],'links':[(l.from_node.name,l.from_socket.name,l.to_node.name,l.to_socket.name) for l in mat.node_tree.links] if mat.use_nodes else []}

def snapshot():
    rig=bpy.data.objects[c.h.base.RIG]
    c.h.carry.b1.ac.play(rig,bpy.data.actions[c.r9.r8.r6.ACTION]);bpy.context.scene.frame_set(1)
    return {'meshes':{o.name:c.h.base.mesh_state(o) for o in bpy.data.objects if o.type=='MESH'},
            'actions':c.h.base.action_digest(),
            'rest':{b.name:[list(map(list,b.matrix_local)),b.parent.name if b.parent else None] for b in rig.data.bones},
            'pose':{p.name:list(map(list,p.matrix_basis)) for p in rig.pose.bones},
            'attachments':{o.name:[o.type,o.parent.name if o.parent else None,o.parent_bone,list(map(list,o.matrix_basis)),list(map(list,o.matrix_parent_inverse))] for o in bpy.data.objects},
            'materials':{m.name:material(m) for m in bpy.data.materials if m.name!=c.MAT}}

bpy.ops.wm.open_mainfile(filepath=str(c.r10.CANDIDATE));before=snapshot()
source_o=bpy.data.objects[c.r9.WOOD]
original_uv=[(u.name,u.active_render) for u in source_o.data.uv_layers]
original_flags=[v.value for v in source_o.data.attributes['sprite_team'].data]
reports={}
repo=c.HERE.parents[2]
sources=json.loads((c.HERE/'layout.json').read_text())['source_sha256']
for key in c.KEYS:
    bpy.ops.wm.open_mainfile(filepath=str(c.candidate(key)));after=snapshot()
    o=bpy.data.objects[c.r9.WOOD];old=before['meshes'][c.r9.WOOD];new=after['meshes'][c.r9.WOOD]
    checks={name:before[name]==after[name] for name in ['actions','rest','pose','attachments','materials']}
    checks['all_other_meshes_exact']=all(after['meshes'][name]==state for name,state in before['meshes'].items() if name!=c.r9.WOOD)
    checks['board_geometry_weights_mount_exact']=all(new[name]==old[name] for name in ['co','groups','weights','basis','inverse','bone']) and all(a[0]==b[0] and a[2]==b[2] for a,b in zip(old['faces'],new['faces'])) and len(old['faces'])==len(new['faces'])
    checks['original_uvs_and_render_selection_exact']=new['uv'][:len(old['uv'])]==old['uv'] and [(u.name,u.active_render) for u in o.data.uv_layers][:len(original_uv)]==original_uv
    checks['one_nonempty_pattern_uv']=len(new['uv'])==len(old['uv'])+1 and o.data.uv_layers[-1].name==c.UV and len(new['uv'][-1])==len(o.data.loops)>0
    checks['continuous_source_plane_projection']=all(abs(d.uv.x-((o.data.vertices[o.data.loops[i].vertex_index].co.x-c.CENTRE[0])/(2*c.RADIUS)+.5))<1e-6 and abs(d.uv.y-((o.data.vertices[o.data.loops[i].vertex_index].co.y-c.CENTRE[1])/(2*c.RADIUS)+.5))<1e-6 for i,d in enumerate(o.data.uv_layers[c.UV].data))
    pi=o.data.materials.find(c.MAT);oi=o.data.materials.find(c.r9.PAINT)
    checks['only_178_front_faces_reassigned']=sum(p.material_index==pi for p in o.data.polygons)==178 and all(p.material_index==(pi if old['faces'][p.index][1]==oi else old['faces'][p.index][1]) for p in o.data.polygons)
    checks['face_team_flags_exact']=[v.value for v in o.data.attributes['sprite_team'].data]==original_flags and sum(v>.5 for v in original_flags)==178
    checks['boss_absent']=c.r10.BOSS not in bpy.data.objects
    mat=bpy.data.materials[c.MAT];nt=mat.node_tree
    mix=nt.nodes['Fixed_pattern_over_team_field'];inv=nt.nodes['Pattern_team_eligibility'];mask=nt.nodes['Sprite_Team_Mask_R12']
    checks['fixed_art_separate_from_team']=mix.inputs[1].is_linked and mix.inputs[2].is_linked and mix.inputs[0].is_linked and mix.inputs[2].links[0].from_node.type=='TEX_IMAGE' and inv.operation=='SUBTRACT' and inv.inputs[0].default_value==1 and inv.inputs[1].links[0].from_socket==mix.inputs[0].links[0].from_socket
    checks['explicit_pixel_mask_excludes_fixed_art']=mask.operation=='MULTIPLY' and mask.inputs[1].links[0].from_node==inv and mask.inputs[0].links[0].from_node.attribute_name=='sprite_team'
    art=nt.nodes['Original_Hoplite_Chi_Rho' if key=='chi_rho' else 'Hoplite_round_artwork'].image
    checks['packed_artwork_present']=bool(art.packed_file) and art.size[0]>0 and art.size[1]>0
    if key=='chi_rho':
        scale=nt.nodes['Equal_axis_Chi_Rho_scale'].inputs[1].default_value
        checks['original_chi_pixels_and_proportions']=hashlib.sha256(art.packed_file.data).hexdigest()=='63f4ea3c9e1feddef0315feb1872fc732e7ce511e23697b4cd3e25061771ffa1' and scale[0]==scale[1]
    else:checks['packed_artwork_matches_native_round_file']=hashlib.sha256(art.packed_file.data).hexdigest()==c.h.base.sha(c.HERE/'artwork'/f'{key}.png')
    if key=='scalloped_star':checks['shaded_border_still_team_eligible']=mix.inputs[1].links[0].from_node.blend_type=='MULTIPLY' and nt.nodes['Team_eligible_border_tone'].image.colorspace_settings.name=='Non-Color'
    manifest=json.loads((c.HERE/key/'manifest.json').read_text())
    checks['saved_candidate_hash']=c.h.base.sha(c.candidate(key))==manifest['candidate_sha256']
    checks['baseline_hash']=c.h.base.sha(c.r10.CANDIDATE)==manifest['baseline_sha256']
    checks['hoplite_sources_unchanged']=all(c.h.base.sha(repo/p)==sha for p,sha in sources.items())
    report={'checks':checks,'coverage':'All saved geometry, mounts, source UVs, original materials, rig/rest, actions and frame-1 pose/fingers compared against accepted R10. Only 178 outward paint faces use the new pattern material and additional planar UV. Fixed art is separate from team field; explicit pixel eligibility supplied for future export. Native atlas-path red/blue full/side/three-quarter/close previews. Static material variants; no new motion or runtime testing. All six R11 choices accepted; these four changed/additional layouts await review.'}
    (c.HERE/key/'audit.json').write_text(json.dumps(report,indent=2));reports[key]=all(checks.values())
    print(key,json.dumps(checks),flush=True)
(c.HERE/'audit_summary.json').write_text(json.dumps(reports,indent=2));assert all(reports.values())
