"""Compute render work from the actual Border Rider playback contract."""

import argparse
from hashlib import sha256
import json
from pathlib import Path


HERE = Path(__file__).resolve().parent
BASE = HERE.parent / 'r164'
VARIANTS = HERE.parent / 'r166'


def phase_map(action, samples, layer, lower_phases):
    """Keep the old slot numbering and mark redundant lower slots explicitly."""
    phases = list(range(samples))
    if action.startswith('moving_aim_') and layer == 'lower':
        if samples != 64 or lower_phases != list(range(0, 64, 2)):
            raise ValueError('The moving horse clock needs a new phase audit')
        return [phase & ~1 for phase in phases]
    return phases


def track(action, samples, layer, options, lower_phases):
    slots = phase_map(action, samples, layer, lower_phases)
    # The upper layer samples its own clock and uses the original seat anchor
    # at every sample, even though the lower atlas only needs a subset.
    anchors = list(range(samples)) if action.startswith(('standing_aim_', 'moving_aim_')) else []
    return dict(layer=layer, options=options, render_source_phases=sorted(set(slots)),
                slot_to_source_phase=slots, keep_original_anchor_phases=anchors)


def plan(demand, actions, appearances, receipts=None):
    reachable = demand['movingLowerPhases']
    literals = set(demand['literalActionNames'])
    if demand['schema'] != 'border-rider-render-demand/1':
        raise ValueError('Unexpected production selector audit')
    if receipts is None:
        receipts = {}
    rows = []
    for action in actions:
        key, samples = action['id'], action['samples']
        if action['facings'] != list(range(8)):
            raise ValueError('All eight facings are required')
        declared = key in literals or any(key.startswith(prefix) and prefix in literals
                                         for prefix in ('standing_aim_', 'moving_aim_'))
        rows.append(dict(action=key, route_seen=declared, source_sha256=action['candidate_sha256'], phases=samples,
                         facings=action['facings'], existing_base_receipt=receipts.get(key),
                         tracks=[track(key, samples, layer, appearances[axis], reachable)
                                 for layer, axis in (('lower', 'coats'), ('upper', 'shields'))]))
    return rows


def render_counts(actions):
    original = sparse = sparse_and_pass_fusion = 0
    for action in actions:
        lower, upper = action['tracks']
        count = len(action['facings'])
        exact_lower = len(lower['render_source_phases']) * count
        exact_upper = len(upper['render_source_phases']) * count
        # Base and coats use six beauty renders, one unique lower team ID,
        # and one class pass. Shield changes need their own upper IDs.
        lower_beauties = len(lower['options'])
        upper_beauties = len(upper['options'])
        original += action['phases'] * count * (lower_beauties + 2 + upper_beauties * 2)
        sparse += exact_lower * (lower_beauties + 2) + exact_upper * upper_beauties * 2
        sparse_and_pass_fusion += exact_lower * lower_beauties + exact_upper * upper_beauties
    return dict(original=original, by_verified_lower_clock=sparse,
                if_same_render_fields_also_qualify=sparse_and_pass_fusion)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('compiled_route_json', type=Path)
    parser.add_argument('--full-plan', action='store_true')
    parser.add_argument('--action', help='Show a single action and its full set of appearances')
    args = parser.parse_args()
    demand = json.loads(args.compiled_route_json.read_bytes())
    appearance = json.loads((VARIANTS / 'plan.json').read_bytes())
    assert len(appearance['coats']) == 6 and len(appearance['shields']) == 7
    sources_data = (BASE / 'inputs.json').read_bytes()
    sources = json.loads(sources_data)['actions']
    receipts = {}
    for action in sources:
        path = BASE / '_work/raw' / action['id'] / 'frames.json'
        if path.is_file():
            data = path.read_bytes()
            receipt = json.loads(data)
            if (receipt['complete'] and receipt['input_sha256']==action['candidate_sha256']
                    and len(receipt['frames'])==action['samples']*len(action['facings'])):
                receipts[action['id']] = sha256(data).hexdigest()
    actions = plan(demand, sources, appearance, receipts)
    if args.action:
        actions = [action for action in actions if action['action'] == args.action]
        if not actions:
            parser.error('Unknown action in the frozen source catalogue')
    result = dict(schema='border-rider-r173-workload/1', source_catalog_sha256=sha256(sources_data).hexdigest(),
                  actions=len(actions), original_frames=sum(a['phases']*8 for a in actions),
                  coats=appearance['coats'], shields=appearance['shields'], native_counts=render_counts(actions),
                  no_current_literal_route=[a['action'] for a in actions if not a['route_seen']],
                  existing_base_raw_receipts=len(receipts),
                  moving_lower_consumed_phases=demand['movingLowerPhases'],
                  upper_simulated_phase_count=len(demand['modeledUpperShotPhases']),
                  policy='Keep all action sources and upper images. Planner only. Original release path and renderer do not yet consume slot aliases.')
    if args.full_plan or args.action:
        result['tracks'] = actions
    print(json.dumps(result, indent=2))


if __name__=='__main__':
    main()
