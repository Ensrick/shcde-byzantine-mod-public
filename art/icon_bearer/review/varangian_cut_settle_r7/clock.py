"""Invertible source-phase/native-time map shared by bake, audit and playback."""
def map_frame(frame, clock):
    knots = clock.get('knots')
    if not knots:
        return clock['first'] + clock['factor'] * (frame - clock['source_first'])
    assert all(b[0] > a[0] and b[1] > a[1] for a, b in zip(knots, knots[1:]))
    for a, b in zip(knots, knots[1:]):
        if frame <= b[0]:
            return a[1] + (frame-a[0])*(b[1]-a[1])/(b[0]-a[0])
    a, b = knots[-2:]
    return b[1] + (frame-b[0])*(b[1]-a[1])/(b[0]-a[0])

def source_phases(clock, probe=False):
    first, last = clock['source_first'], clock['active_source_end']
    if probe:
        return [first, 97, 105, 115, 120, last]
    return list(range(first, int(last)+1)) + ([] if last == int(last) else [last])
