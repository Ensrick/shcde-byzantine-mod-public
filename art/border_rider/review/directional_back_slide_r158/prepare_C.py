"""Preserve B; replace its fixed world-Y envelope with actual torso coordinates."""
from pathlib import Path
O = Path(__file__).resolve().parent
for ident in ('standing_aim_3', 'standing_aim_4'):
    s = (O / ('build_' + ident + '_B.py')).read_text()
    first = s.index('settings={')
    last = s.index('guides=[];bands=[]', first)
    replacement = "settings={'offset_deg':-20,'slide_gain':.75,'height_offset_m':0,'support_space':'actual anatomical torso'};side_ref=np.array(r155['shaft_saddle_side_bearing'])\nfrom local_back_path import capture,axes\nstates,filtered_x,filtered_y,global_lift=capture(bpy.data.objects,read,geo,body_frame,torso_hull,ref,tack_ref,r0,side_ref,bottom_ref,port_local)\n"
    s = s[:first] + replacement + s[last:]
    old = 'axis=np.array([filtered_x[j],filtered_y[j],1.]);axis/=np.linalg.norm(axis)'
    assert s.count(old) == 1
    s = s.replace(old, 'back,side=axes(theta);axis=rot@(side*filtered_x[j]+back*filtered_y[j]+np.array([0.,0,1.]));axis/=np.linalg.norm(axis)')
    s = s.replace(ident + '_B.', ident + '_C.').replace(ident + '_B_', ident + '_C_').replace('R158B.blend', 'R158C.blend')
    s = s.replace('Continuous unwrapped torso yaw with smooth back-hemisphere saturation;', 'Continuous unwrapped torso yaw, smooth back-hemisphere saturation and torso-coordinate shaft support;')
    target = O / ('build_' + ident + '_C.py')
    assert not target.exists()
    target.write_text(s, encoding='utf-8')
    for role in ('audit', 'render'):
        s = (O / (role + '_' + ident + '_B.py')).read_text().replace(ident + '_B.', ident + '_C.').replace(ident + '_B_', ident + '_C_').replace('render_' + ident + '_B', 'render_' + ident + '_C')
        target = O / (role + '_' + ident + '_C.py')
        assert not target.exists()
        target.write_text(s, encoding='utf-8')
    for role in ('build', 'audit', 'render'):
        p = O / (role + '_' + ident + '_C.py')
        compile(p.read_text(), str(p), 'exec')
print('Prepared C with body-relative support; every original pose remains protected.')
