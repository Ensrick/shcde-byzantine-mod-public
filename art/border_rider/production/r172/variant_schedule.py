"""Create a per-action render schedule that keeps the R166 appearance contract."""
import argparse
import json
from pathlib import Path


HERE = Path(__file__).resolve().parent
BASE = HERE.parent/'r164'
VARIANTS = HERE.parent/'r166'


def schedule(plan, actions, reuse, same_render_fields=False):
    for motion in plan['actions']:
        name = motion['id']
        if name not in actions:
            continue
        expressions = []
        for layer, family, options in (('lower','coat',plan['coats']),('upper','shield',plan['shields'])):
            for index, option in enumerate(options):
                if index == 0 and name in reuse:
                    fields = ['reuse_verified_base']
                elif same_render_fields and (index == 0 or family == 'shield'):
                    fields = ['beauty_and_fields']
                else:
                    fields = ['beauty']
                    if index == 0 or family == 'shield':
                        fields.append('team_id')
                    if index == 0 and family == 'coat':
                        fields.append('layer_class')
                expressions.append(dict(axis=family,key=option,layer=layer,passes=fields))
        yield dict(action=name,source=motion['candidate'],scene_sha256=motion['candidate_sha256'],
                   phases=motion['samples'],facings=motion['facings'],appearances=expressions)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--action',action='append',default=[])
    args=parser.parse_args()
    plan=json.loads((VARIANTS/'plan.json').read_bytes())
    known={row['id'] for row in plan['actions']}
    picked=set(args.action) or known
    if picked-known:
        parser.error('Unknown frozen action')
    # Compare a fresh unit so reuse from previous runs does not inflate the
    # claimed render-side improvement. Frozen release inputs remain authoritative.
    legacy=list(schedule(plan,picked,set()))
    candidate=list(schedule(plan,picked,set(),same_render_fields=True))

    def count(jobs):
        return sum(item['phases'] * len(item['facings']) * sum(len(job['passes']) for job in item['appearances'])
                   for item in jobs)

    assert all(len(row['appearances'])==13 for row in candidate)
    print(json.dumps(dict(scope='work-count projection; same-render field qualification pending',actions=len(candidate),
                          appearances_per_action=13,legacy_render_calls=count(legacy),
                          proposed_render_calls=count(candidate),job_order=candidate),indent=2))


if __name__=='__main__':
    main()
