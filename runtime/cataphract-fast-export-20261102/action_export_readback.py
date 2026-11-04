"""Read-only policy adapter for the finite, opt-in production action scope.

The existing ActionPoolReadback owns the sole native manager. Bind its mutable
backend state to the actual pool, never the forwarding cleanup wrapper. This
adapter does not evict images or change source/prepared-cache inputs.
"""


def action_scope(capture, source_guard, *, bpy, execution, source_ref, identity, verify_inputs):
    from action_readback import ActionPoolReadback, validate_entry
    from image_residency import ImageResidency
    cap = capture.readback_capture
    if cap is capture or getattr(cap, "render_backend", None) is not None:
        raise RuntimeError("Explicit unbound inner production capture required")
    images = ImageResidency(lambda: bpy.data.images, lambda: cap.images.keys,
        lambda: bpy.context.scene, materials_getter=lambda: bpy.data.materials,
        main_identity=identity)
    entry = dict(source_guard=source_guard, image_bookend=images.begin_bookend(),
        execution_inputs=execution.receipt(), source_ref=source_ref,
        action=execution.action, main_identity=identity())

    def pre_close():
        source = capture.verify()
        execution_bookend = execution.verify("before_direct_backend_release")
        verified = execution.receipt()
        if source.get("source") != source_guard.get("source"):
            raise RuntimeError("Protected production source identity changed")
        validate_entry(dict(entry, source_guard=source, execution_inputs=verified), cap, identity())
        image = images.finish_bookend()
        if image.get("preserved") is not True:
            raise RuntimeError("Protected production image/node/payload bookend failed")
        verify_inputs("before-readback-close")
        return dict(source_guard=source, execution_inputs=verified, execution_bookend=execution_bookend,
                    image_bookend=image)

    return ActionPoolReadback(cap, "pbr2x", pre_close, entry)
