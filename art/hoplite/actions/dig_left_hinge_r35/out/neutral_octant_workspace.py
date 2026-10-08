"""Small -90/-135 intact LH neutral-shoulder sphere probe; no limit edits."""
from pathlib import Path

HERE = Path(__file__).resolve().parent
DONOR = HERE / 'neutral_workspace.py'
source = DONOR.read_text(encoding='utf-8')
source = source.replace('"""Shared rigid-body neutral-forearm workspace; bounded analytic circle only."""',
                        '"""Declared LH -90/-135 orbit workspace, RH current +45, bounded analytic spheres."""')
source = source.replace("Mh['l']=tool@Matrix.Rotation(math.radians(-45),4,'Z')@tool.inverted()@Mh['l']",
    "tool_base=tool.copy(); contacts={s:tool.inverted()@Mh[s] for s in 'lr'}\n"
    "cal=json.loads(inspection.CAL.read_text(encoding='utf-8'))\n"
    "current_orbit=None; current_tool_shift=None\n"
    "shift_axis=WORLD['pelvis'].translation-(tool@Vector((0,0,.35)));shift_axis.z=0;shift_axis.normalize()")
source = source.replace("rows=[];families=[];wins=[];t0=time.monotonic()", "rows=[];families=[];wins=[];role_refusals=[];t0=time.monotonic()")
source = source.replace("for n,M in BASE.items():pb[n].matrix_basis=M\n bpy.context.view_layer.update();shield.matrix_world=WORLD['spine_02']@mount",
    "for n,M in BASE.items():pb[n].matrix_basis=M\n bpy.data.objects['B3_Shovel'].matrix_world=tool\n bpy.context.view_layer.update();shield.matrix_world=WORLD['spine_02']@mount")
source = source.replace("fam={'label':label,", "fam={'LH_orbit_deg':current_orbit,'tool_shift_world_m':vv(current_tool_shift),'label':label,")
source = source.replace("row={'family':label,", "row={'LH_orbit_deg':current_orbit,'tool_shift_world_m':vv(current_tool_shift),'family':label,")
source = source.replace('time.monotonic()-t0>38', 'time.monotonic()-t0>65')
source = source.replace("row['LH_world_down_m']=LHdown;row['LH_torso_outward_from_shoulder_m']=(bodyF.inverted()@(elbows['l']-LHS)).x",
    "row['LH_world_down_m']=LHdown;row['LH_torso_outward_from_shoulder_m']=(bodyF.inverted()@(elbows['l']-LHS)).x\n"
    "  cc,rr,uu=solver._circle('l',LHS,Mh['l'].translation);dd=Vector((0,0,-1));dd=(dd-uu*dd.dot(uu)).normalized()\n"
    "  row['LH_pole_dot_projected_world_down']=(elbows['l']-cc).normalized().dot(dd)")
source = source.replace("if LHdown<.05:", "if LHdown<.05 or row['LH_pole_dot_projected_world_down']<=0:")
source = source.replace("  rows.append(row)\n  if row['geometry_pass']:",
    "  if row['geometry_pass']:\n"
    "   try:\n"
    "    row['shaft']=inspection.wood.shaft_body_geometry(cal)\n"
    "    blade=inspection.blade_surface();row['blade_legs']=inspection.blade_leg_geometry(blade)\n"
    "    row['actual_blade_z_min_m']=min(q.z for q in blade['verts'])\n"
    "    ray=inspection.projection(tool@Vector((0,0,1.3)),tool.to_3x3().col[2].normalized());row['shaft_down_ground_ray_world_m']=vv(ray)\n"
    "    row['geometry_pass']=row['actual_blade_z_min_m']>=-2e-5 and row['shaft']['closed_hull_inside_sample_count']==0 and row['shaft']['minimum_working_octagon_surface_gap_m']<=.10\n"
    "    for kind in ('crossing','coplanar_overlap','touching','degenerate'):\n"
    "     row['geometry_pass']=row['geometry_pass'] and row['shaft']['shaft_cuirass_actual_triangle_test']['narrow_phase'][kind]==0\n"
    "    for pair in row['blade_legs']['pairs'].values():\n"
    "     for test in ('actual_triangle_test','conservative_blade_left_hull_triangle_test'):\n"
    "      row['geometry_pass']=row['geometry_pass'] and not any(pair[test]['narrow_phase'][kind] for kind in ('crossing','coplanar_overlap','touching','degenerate'))\n"
    "     for test in ('blade_samples_inside_left_hull','left_samples_inside_blade_hull'):\n"
    "      row['geometry_pass']=row['geometry_pass'] and pair[test]['inside_count']==0\n"
    "   except ValueError as ex:row['geometry_pass']=False;row['additional_geometry_refusal']=str(ex)\n"
    "  rows.append(row)\n  if row['geometry_pass']:")
begin = source.index("family(f0['l'],f0['r'],'both_exact_neutral_forearm')")
end = source.index('for p,digest in pins.items():', begin)
source = source[:begin] + """
for orbit in (-90,-135):
 for shift in (0,.04,.08,-.04,-.08):
  if wins or time.monotonic()-t0>65:break
  current_orbit=orbit;current_tool_shift=shift_axis*shift
  tool=tool_base.copy();tool.translation+=current_tool_shift
  Mh={s:tool@contacts[s] for s in 'lr'}
  Mh['l']=tool@Matrix.Rotation(math.radians(orbit),4,'Z')@contacts['l']
  palms={s:(Mh[s].to_3x3()@solver.axes[s][2]).normalized().z for s in 'lr'}
  if palms['l']<=0 or palms['r']>=0:
   role_refusals.append({'LH_orbit_deg':orbit,'tool_shift_world_m':vv(current_tool_shift),'palms':palms});continue
  f0={s:(Mh[s].to_3x3()@solver.axes[s][0]).normalized() for s in 'lr'}
  family(f0['l'],f0['r'],'both_exact_neutral_forearm')
  if not wins and time.monotonic()-t0<60:
   radial=(Mh['r'].to_3x3()@solver.axes['r'][1]).normalized()
   for deg in (5,-5):
    family(f0['l'],Matrix.Rotation(math.radians(deg),3,radial)@f0['r'],'RH_forearm_swing_'+str(deg))
    if wins or time.monotonic()-t0>65:break
 if wins:break
""" + source[end:]
source=source.replace("out=H/'out/neutral_workspace.json'", "out=H/'out/neutral_octant_workspace.json'")
source=source.replace("saved=H/'out/neutral_workspace.blend'", "saved=H/'out/neutral_octant_workspace.blend'")
source=source.replace("'families':families,'rows':rows,", "'donor':g._receipt(DONOR),'role_refusals':role_refusals,'families':families,'rows':rows,")
source=source.replace("'scope':'ONE_INITIAL_DIAGNOSTIC_NOT_ACCEPTANCE. Exact neutral forearm targets,", "'scope':'ONE_INITIAL_DIAGNOSTIC_NOT_ACCEPTANCE. Declared LH -90/-135 octant contacts, RH fixed current +45; same source fists/fingers/roles. Exact neutral forearm targets,")
exec(compile(source,str(__file__),'exec'),globals())
