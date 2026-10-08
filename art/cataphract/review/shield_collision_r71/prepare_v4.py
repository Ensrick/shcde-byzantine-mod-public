from intake import *
t=(H/'simulate_v2.py').read_text(encoding='utf-8')
t=t.replace("k.interpolation='LINEAR'", "k.interpolation='CONSTANT' if 'kinematic' in fc.data_path else 'LINEAR'")
t=t.replace('round_v2_free','round_v4_free').replace('round_v2_point','round_v4_point')
(H/'simulate_v4.py').write_text(t,encoding='utf-8')
