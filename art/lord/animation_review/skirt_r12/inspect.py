"""Inspect the actual unbound skirt and trouser complaint surfaces."""
from pathlib import Path
F=Path(__file__).resolve();p=F.parent.parent/'tilted_guard_r5.py';__file__=str(p)
exec(compile(p.read_text().split("\nif MODE=='build':")[0],str(p),'exec'))
__file__=str(F);ROOT=F.parent
SOURCE=ROOT.parent/'combat_r11/ready58a/Lord_R11_Combat_Stance.blend'
assert sha(bpy.data.filepath)=='6875b5c7c6ab2f9fb87f10252a8c4fafa349533978213c5fe51b9c41091b023d'
skirt=bpy.data.objects['Lord_R25_AsImported_Donor_Skirt'];co,tris=gk.world_mesh(skirt)
before=json.loads((ROOT.parent/'combat_r11/body_manifest.json').read_text())['dependent_static_objects'][skirt.name]['source_world']
source_co=np.array([list(Matrix(before)@v.co) for v in skirt.data.vertices])
np.savez_compressed(ROOT/'source_surfaces.npz',**{o.name:gk.world_mesh(o)[0] for o in bpy.data.objects if o.type=='MESH' and not o.hide_render},original_carry_skirt=source_co)
contacts={n:len(gk.world_bvh(skirt).overlap(gk.world_bvh(bpy.data.objects[n]))) for n in ['Male_Peasant_Legs','Male_Peasant_Body','Lord_Varangian_BootGreave_L','Lord_Varangian_BootGreave_R']}
materials={m.name:len([p for p in skirt.data.polygons if p.material_index==i]) for i,m in enumerate(skirt.data.materials)}
report={'source_sha256':sha(SOURCE),'protected':snapshot(),'source_world_matrix':before,
 'current_world_matrix':[list(r) for r in skirt.matrix_world],'original_carry_bounds':[source_co.min(0).tolist(),source_co.max(0).tolist()],
 'bounds':[co.min(0).tolist(),co.max(0).tolist()],'vertices':len(co),'triangles':len(tris),'materials':materials,
 'vertex_groups':[(g.name,len([v for v in skirt.data.vertices if any(x.group==g.index and x.weight>.001 for x in v.groups)])) for g in skirt.vertex_groups],
 'parent':skirt.parent.name if skirt.parent else None,'modifiers':[(m.name,m.type) for m in skirt.modifiers],
 'selected_surface_crossings':contacts,'script_sha256':sha(F)}
(ROOT/'inspection.json').write_text(json.dumps(report,indent=2))
print('## Skirt inspection',json.dumps({k:report[k] for k in ['original_carry_bounds','bounds','vertices','triangles','materials','vertex_groups','parent','modifiers','selected_surface_crossings']}),flush=True)
