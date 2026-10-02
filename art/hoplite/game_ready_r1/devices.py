import bpy
p=bpy.context.preferences.addons["cycles"].preferences
p.compute_device_type="OPTIX"
p.get_devices()
print([(d.name,d.type) for d in p.devices],flush=True)
