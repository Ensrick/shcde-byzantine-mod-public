"""Source samples used by the first playable Mameluk export."""


def source_phase(phase, count, action, split):
    if split == 'upper':
        # Explicit last nocked / first released native frames.
        samples = (0, 3, 6, 9, 12, 15, 17, 19, 20, 21, 23, 25, 27, 29, 31)
    elif split == 'lower' or action == 'melee':
        return phase
    elif action in ('death', 'arrow_death'):
        samples = (0, 2, 4, 6, 8, 10, 12, 14, 16, 18, 20, 22, 23)
    else:
        samples = tuple(range(0, count, 2))
    return max(sample for sample in samples if sample <= phase)
