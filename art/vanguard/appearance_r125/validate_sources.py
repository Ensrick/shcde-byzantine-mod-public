"""Exercise the appearance/mask adapter on every currently exported source."""
import bpy,json,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent;R=HERE.parents[2];O=Path('C:/CodexArtReviews/vanguard-r125')
sys.path[:0]=[str(HERE),str(R/'art/cataphract/candidates/rear_trim_r7')]
import material_adapter as adapter,common as checks
groups=json.loads(Path('D:/Codex-art-work/shcde-byzantine-mod/vanguard-game-r123/plan.json').read_text())['groups']
groups+=json.loads((R/'art/vanguard/game_ready_r122/plan.json').read_text())['groups']
art=next(a for a in json.loads((HERE/'artwork_manifest.json').read_text()) if a['key']=='tetragrammatic_cross')
rows=[]
for g in groups:
    p=Path(g['scene']);assert checks.sha(p)==g['sha256']
    bpy.ops.wm.open_mainfile(filepath=str(p))
    meshes=[o for o in bpy.context.scene.objects if o.type=='MESH']
    geo={o.name:checks.mesh_hash(o) for o in meshes};rigs={o.name:checks.rig_hash(o) for o in bpy.context.scene.objects if o.type=='ARMATURE'}
    indices={o.data:[f.material_index for f in o.data.polygons] for o in meshes}
    uv={o.data:{u.name:checks.digest([list(d.uv) for d in u.data]) for u in o.data.uv_layers} for o in meshes}
    materials={m.name:checks.material_hash(m) for m in bpy.data.materials}
    changed=adapter.install(art)
    untouched=[o for o in meshes if o.data.name not in changed['shield_meshes']]
    assert all(checks.mesh_hash(o)==geo[o.name] for o in untouched)
    assert all(checks.rig_hash(bpy.data.objects[n])==h for n,h in rigs.items())
    assert all(checks.material_hash(bpy.data.materials[n])==h for n,h in materials.items())
    assert all(all(checks.digest([list(d.uv) for d in data.uv_layers[n].data])==h for n,h in layers.items()) for data,layers in uv.items())
    mats=adapter.apply_mask(meshes)
    assert all([f.material_index for f in data.polygons]==old for data,old in indices.items())
    adapter.restore_mask(mats)
    assert all([f.material_index for f in data.polygons]==old for data,old in indices.items())
    assert all(tuple(data.materials)==old for data,old in mats.items())
    assert checks.sha(p)==g['sha256']
    rows.append({'group':g['name'],'source':str(p),'sha256':g['sha256'],'mesh_count':len(meshes),'rig_count':len(rigs),'source_geometry_pose_uv_materials_and_disk_bytes_preserved':True,'material_index_roundtrip':'pass'})
    print('PASS SOURCE',g['name'],flush=True)
(O/'source_checks.json').write_text(json.dumps({'groups':rows,'limits':'All 12 approved currently exported scene inputs inspected at saved pose. No action edits, new motion approval, full sprite export or game acceptance.'},indent=2)+'\n')
