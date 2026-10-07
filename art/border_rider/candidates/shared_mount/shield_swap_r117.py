"""R117: put the approved round Chi-Rho Sentinel shield on a rebuilt melee scene.

Same mounting as sentinel_shields_r51.main() did for R47: hide the obsolete
procedural BR_Chi_Rho_Shield_Arm/_Saddle, append the approved chi_rho pattern
parts with sentinel_shields_r51.append_pattern, place the root at the old arm
shield's mount times the registry fit, and parent it to the same bone. No rider
anatomy, action or other material changes.
  run_blender.ps1 -Blend <rebuilt jab .blend> -Script shield_swap_r117.py -ScriptArgs <output .blend>
"""
import sys,json
from pathlib import Path
import bpy
HERE=Path(__file__).resolve().parent;sys.path.insert(0,str(HERE))
import sentinel_shields_r51 as r51
base=r51.base

def main():
    out=Path(sys.argv[sys.argv.index('--')+1]);source=Path(bpy.data.filepath);source_sha=r51.sha(source)
    scene=bpy.context.scene;scene.frame_set(1);bpy.context.view_layer.update()
    import team_cloth_r29,idle_padded_r6
    protected={o.name:team_cloth_r29.geometry_digest(o) for o in bpy.data.objects if o.type=='MESH'}
    materials={m.name:idle_padded_r6.material_signature(m) for m in bpy.data.materials if m.use_nodes and m.node_tree}
    old=bpy.data.objects['BR_Chi_Rho_Shield_Arm'];mount_world=old.matrix_world.copy()
    old.hide_render=True;old.hide_viewport=True;bpy.data.objects['BR_Chi_Rho_Shield_Saddle'].hide_render=True
    row=next(x for x in json.loads(r51.REGISTRY.read_text())['patterns'] if x['key']=='chi_rho')
    root,parts,fit,donor=r51.append_pattern(row)
    root.matrix_world=mount_world@fit;base.br.parent_keep(root,old.parent,old.parent_bone);bpy.context.view_layer.update()
    for name,digest in protected.items():assert team_cloth_r29.geometry_digest(bpy.data.objects[name])==digest,name
    for name,signature in materials.items():assert idle_padded_r6.material_signature(bpy.data.materials[name])==signature,name
    out.parent.mkdir(parents=True,exist_ok=True);bpy.ops.wm.save_as_mainfile(filepath=str(out),compress=True)
    receipt=dict(source=str(source),source_sha256=source_sha,candidate=str(out),candidate_sha256=r51.sha(out),
        pattern=row['key'],donor_sha256=row['candidate_sha256'],mount_bone=old.parent_bone,
        protected_geometry_preserved=True,protected_materials_preserved=True,installed=False)
    out.with_suffix('.json').write_text(json.dumps(receipt,indent=2),encoding='utf-8')
    print('## R117 round shield mounted',out.name,flush=True)

if __name__=='__main__':main()
