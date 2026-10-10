"""Reserve uncommitted portions of capped OWN child budgets, never foreign memory.

Available system commit already excludes allocated child memory. Counting the
whole cap again needlessly prevents overlap. Missing/stale telemetry reserves
the entire cap. The independent watchdog still enforces caps and system reserve.
"""
import json

GIB = 2**30

def remaining(job, cap, now):
    try:
        row = json.loads((job / 'live.json').read_text())
        age = now - row['atMonotonic']
        used = row['privateBytes']
        if not 0 <= age <= 2 or not 0 <= used <= cap:
            return cap
        return cap - used
    except (OSError, ValueError, KeyError, TypeError):
        return cap

def required(new_cap, owned, now):
    return new_cap + 3*GIB + sum(remaining(job, cap, now) for job, cap in owned.items())

if __name__ == '__main__':
    import tempfile
    from pathlib import Path
    with tempfile.TemporaryDirectory() as tmp:
        p = Path(tmp); cap = 8*GIB
        assert required(cap, {}, 10) == 11*GIB
        assert required(cap, {p:cap}, 10) == 19*GIB
        (p/'live.json').write_text(json.dumps({'atMonotonic':9,'privateBytes':6*GIB}))
        assert required(cap, {p:cap}, 10) == 13*GIB
        assert required(cap, {p:cap}, 12) == 19*GIB
        (p/'live.json').write_text(json.dumps({'atMonotonic':9,'privateBytes':9*GIB}))
        assert required(cap, {p:cap}, 10) == 19*GIB
        (p/'live.json').write_text('{')
        assert required(cap, {p:cap}, 10) == 19*GIB
    print('PASS capped-commit reservation: allocated bytes counted once; stale/invalid/unstarted full reservation;3GiB reserve.')
