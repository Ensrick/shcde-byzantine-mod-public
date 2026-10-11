"""JSON-stable native signatures without changing the frozen R29 helper."""
import json
def canonical_signature(value):
    return json.loads(json.dumps(value,allow_nan=False))
def signature():
    from model_signature import signature as native_signature
    return canonical_signature(native_signature())
def differences(a,b):
    a,b=canonical_signature(a),canonical_signature(b)
    return {k:[n for n in sorted(set(a[k])|set(b[k])) if a[k].get(n)!=b[k].get(n)] for k in a}
