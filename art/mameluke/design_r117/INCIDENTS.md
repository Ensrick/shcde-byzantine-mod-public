# R117 source adoption

The initial scale-death pilot completed33 native pose/finger checks but failed
before saving: Blender's library loader mutated the assigned role-name list
into Objects, producing non-string receipt keys. The native source was never
written. Preserve `scale_death_pilot1` logs and frozen input scripts.

The role index is now an immutable tuple, and the loader receives a separate
list. A nonempty string-key assertion immediately after loading guards this
actual boundary. New saved-native and visual checks are still required; the
earlier successful pose checks alone are not a completed model or animation.
