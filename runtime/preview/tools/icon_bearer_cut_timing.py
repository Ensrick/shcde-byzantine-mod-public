"""The selected, author-approved cut clock; no Blender or game side effects."""
import json
import math
from pathlib import Path

REPO = Path(__file__).resolve().parents[3]
PROFILE_PATH = REPO / 'art/icon_bearer/cut_playback.json'


def load_profile():
    p = json.loads(PROFILE_PATH.read_text(encoding='utf-8'))
    if p['schema'] != 'icon_bearer_cut_playback/1' or p['state'] != 'TIMING_APPROVED':
        raise ValueError('Icon Bearer cut timing has no author approval')
    if p['rate'] != 0.8 or p['source_fps'] != 30 or p['export_phases'] != 64:
        raise ValueError('Selected cut clock differs from approved R19')
    a, b = p['active_source_frames']
    if a != 85 or b != 121.75 or not math.isclose(p['active_seconds'], (b-a)/(p['source_fps']*p['rate'])):
        raise ValueError('Selected cut interval differs from the reviewed complete action')
    knots = p['native_clock_knots']
    if not all(b[0] > a[0] and b[1] > a[1] for a, b in zip(knots, knots[1:])):
        raise ValueError('Cut native clock must increase strictly')
    current = json.loads((REPO / p['review']).read_text(encoding='utf-8'))
    if (current['state'] != 'TIMING_APPROVED' or current['rate'] != p['rate'] or
            current['candidate_sha256'] != p['scene_sha256'] or
            current['approval']['review_commit'] != p['approval']['review_commit'] or
            current['approval']['author_words'] != p['approval']['author_words']):
        raise ValueError('Cut selector and author approval disagree')
    return p


def source_frame(phase, profile):
    if not isinstance(phase, int) or not 0 <= phase < profile['export_phases']:
        raise ValueError('Cut phase is outside its private bank')
    a, b = profile['active_source_frames']
    return a + phase * (b-a)/(profile['export_phases']-1)


def native_frame(phase, profile):
    f = source_frame(phase, profile)
    for a, b in zip(profile['native_clock_knots'], profile['native_clock_knots'][1:]):
        if a[0] <= f <= b[0]:
            return a[1] + (f-a[0])*(b[1]-a[1])/(b[0]-a[0])
    raise ValueError('Cut phase has no native clock segment')


def runtime_seconds(phase, profile):
    return (source_frame(phase, profile)-profile['active_source_frames'][0])/(profile['source_fps']*profile['rate'])
