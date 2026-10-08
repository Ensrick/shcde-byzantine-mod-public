"""Use the whole-action retimer without Blender's near-key merge loss.

Original source keys have priority over nearby numerical samples. Blender's
FCurve.update merges keys less than about .01 frames apart; retaining both in
the expected report silently loses one in the actual saved curve. The original
operator is kept untouched; actual whole-rig equivalence still gates the result.
"""
from pathlib import Path
HERE=Path(__file__).resolve().parent;REPO=HERE.parents[3]
path=REPO/'art/reference_workflow/checks/retime_action.py';code=path.read_text()
old='    targets = sorted(targets)\n'
assert code.count(old)==1
new='''    import bisect
    semantic = sorted(set(map_frame(float(point.co.x),knots)
                          for curve in curves for point in curve.keyframe_points))
    assert all(b-a>.011 for a,b in zip(semantic,semantic[1:])), 'Original semantic keys too close'
    kept=list(semantic)
    for t in sorted(targets):
        i=bisect.bisect_left(kept,t)
        if (i and t-kept[i-1]<.011) or (i<len(kept) and kept[i]-t<.011):continue
        kept.insert(i,t)
    targets=kept
'''
code=code.replace(old,new)
exec(compile(code,str(path),'exec'),{'__file__':str(path),'__name__':'__main__'})
