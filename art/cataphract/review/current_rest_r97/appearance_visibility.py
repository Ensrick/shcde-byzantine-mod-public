def set_source_visibility(ob,visible):
    """A geometry carrier can be hidden while its actual display children render."""
    ob.hide_render=not bool(visible)
    ob.hide_viewport=False
    ob.hide_set(False)

def freeze_appearance_action(ob):
    """Appearance references must not replay archived death-only transforms."""
    if ob.animation_data and ob.animation_data.action:
        ob.animation_data.action.use_fake_user=True
        ob.animation_data_clear()
