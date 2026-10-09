"""Second fresh fit: unchanged policy, finer static end-grip selection."""
from pathlib import Path
H=Path(__file__).resolve().parent
source=(H/'build_static_a.py').read_text(encoding='utf-8')
assert source.count("Vector((.075,-.34,.01))")==1
source=source.replace("Vector((.075,-.34,.01))","Vector((.075,-.45,.01))")
source=source.replace("fresh_end_grip_a","fresh_end_grip_b")
old="except ArmFitError as e:row['refusals'].append({'side':s,'orbit':orbit,'reason':str(e)})"
assert source.count(old)==1
new="""except ArmFitError as e:
                            refuse={'side':s,'orbit':orbit,'reason':str(e),'S':list(S),'W':list(Mh.translation)};row['refusals'].append(refuse)
                            if s=='r' and orbit in (60,90):
                                E,fit,fine=select_static_fine(solver,s,Mh,guide);refuse['fine']=fine
                                if E is not None:
                                    solver.apply(s,Mh,E);row['arms'][s]={'fit':fit,'orbit':orbit,'S':list(S),'E':list(E),'W':list(Mh.translation),'palm_z':palm};declared[s]=G;found=True;break"""
source=source.replace(old,new)
exec(compile(source,str(H/'build_static_a.py'),'exec'))
