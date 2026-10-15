"""Camera visibility isolates export layers without overriding animated hide_render.

Call after evaluating the source frame and before each beauty/ID render. Source
visibility curves retain their own semantics. Never save this temporary render
state into an approved scene. Restore the recorded camera flags after the pass.
"""

def camera_flags(objects):
    result = {o: bool(o.visible_camera) for o in objects}
    for o in result:
        data = o.animation_data
        curves = list(data.drivers) if data else []
        if data and data.action:
            curves += list(data.action.fcurves)
        if any(c.data_path == 'visible_camera' for c in curves):
            raise RuntimeError('Camera visibility is animated; layer isolation needs another route: '+o.name)
    return result

def set_layer(objects, upper, layer, original):
    if layer not in ('lower','upper'):
        raise ValueError(layer)
    for o in objects:
        o.visible_camera = original[o] and (layer != 'lower' or o not in upper)

def verify_after_render(objects, upper, layer, original):
    for o in objects:
        expected = original[o] and (layer != 'lower' or o not in upper)
        if bool(o.visible_camera) != expected:
            raise RuntimeError('Render undid camera isolation: '+o.name)

def restore(original):
    for o, state in original.items():
        o.visible_camera = state
