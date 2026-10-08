from intake import *
t=(H/'simulate_v4.py').read_text(encoding='utf-8')
old="if '--free' in sys.argv: bpy.data.objects.remove(joint,do_unlink=True)"
new="if '--free' in sys.argv:\n bpy.data.objects.remove(joint,do_unlink=True)\n bpy.data.objects.remove(anchor,do_unlink=True) # no tiny driver collider inside a released board"
assert old in t;t=t.replace(old,new).replace('round_v4_free','round_v5_free').replace('round_v4_point','round_v5_point')
(H/'simulate_v5.py').write_text(t,encoding='utf-8')
