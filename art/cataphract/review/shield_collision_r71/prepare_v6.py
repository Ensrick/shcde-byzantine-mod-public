from intake import *
t=(H/'simulate_v3.py').read_text(encoding='utf-8')
t=t.replace("k.interpolation='LINEAR'", "k.interpolation='CONSTANT' if 'kinematic' in fc.data_path else 'LINEAR'")
old="if '--free' in sys.argv: bpy.data.objects.remove(joint,do_unlink=True)"
assert old in t
t=t.replace(old,"if '--free' in sys.argv:\n bpy.data.objects.remove(joint,do_unlink=True)\n bpy.data.objects.remove(anchor,do_unlink=True)")
t=t.replace('round_v3_free','round_v6_free').replace('round_v3_point','round_v6_point')
(H/'simulate_v6.py').write_text(t,encoding='utf-8')
