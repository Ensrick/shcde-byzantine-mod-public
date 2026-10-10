from pathlib import Path
H=Path(__file__).resolve().parent
s=(H.parent/'dig_tgrip_amplitude_r45/check_saved.py').read_text(encoding='utf-8').replace('r45','r46').replace('R45','R46')
s=s.replace("legs[s]={'flex':flex,'sole_error':sole_error}","axis=(foot-hip).normalized();pole=knee-hip-axis*(knee-hip).dot(axis);forward=pole.dot(Vector((0,-1,0)));legs[s]={'flex':flex,'sole_error':sole_error,'forward_dot':forward}")
s=s.replace("if not 4<flex<45 or sole_error>2e-5:viol.append('planted_native_soft_knee_'+s)","if not 4<flex<75 or sole_error>2e-5 or forward<=0:viol.append('planted_native_forward_knee_'+s)")
s=s.replace("if err(W@pb['pelvis'].matrix,pelvis)>2e-5:viol.append('pelvis_motion')", "hip_displacement=(W@pb['pelvis'].matrix).translation-pelvis.translation\n if 145<=frame<=193 and T.to_3x3().col[1].z<.5:viol.append('corrected_scoop_not_up_during_lift')")
s=s.replace("'crossbar_tilt_deg':", "'hip_displacement':list(hip_displacement),'cup_up_dot':T.to_3x3().col[1].z,'crossbar_tilt_deg':")
s=s.replace('feet/knees/fingers/pelvis/shield and recovery','planted feet/forward knees/fingers/moving pelvis/shield, corrected cup during lift and recovery')
(H/'check_saved.py').write_text(s,encoding='utf-8')
