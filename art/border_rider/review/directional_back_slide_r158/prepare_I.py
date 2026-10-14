from pathlib import Path
O=Path(__file__).resolve().parent
s=(O/'build_standing_aim_3_B.py').read_text();start=s.index('settings={');end=s.index('guides=[];bands=[]',start)
s=s[:start]+"settings={'law':'continuous back contact with small saddle-side slip','saddle_side_slip_x_m':-.035,'saddle_side_slip_y_m':.12,'back_surface_clearance_m':.035};side_ref=np.array(r155['shaft_saddle_side_bearing'])\nfrom local_back_path_I import capture\nstates,filtered_x,filtered_y,global_lift=capture(bpy.data.objects,read,geo,body_frame,torso_hull,ref,tack_ref,r0,side_ref,bottom_ref,port_local)\n"+s[end:]
s=s.replace('standing_aim_3_B.','standing_aim_3_I.').replace('standing_aim_3_B_','standing_aim_3_I_').replace('R158B.blend','R158I.blend')
(O/'build_standing_aim_3_I.py').write_text(s,encoding='utf-8')
prefix=s[:s.index('guides=[];bands=[]')]
tail=(O/'probe_path_E.py').read_text();tail=tail[tail.index("guide=mesh('R158_Probe_Guide'"):]
tail=tail.replace('path_probe_E.json','path_probe_I.json').replace('PATH PROBE E','PATH PROBE I')
p=O/'probe_path_I.py';compile(prefix+tail,str(p),'exec');p.write_text(prefix+tail,encoding='utf-8')
print('Prepared a small smooth saddle-side slip; original actors untouched, no invented support mesh.')
