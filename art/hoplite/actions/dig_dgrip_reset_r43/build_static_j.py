"""One coupled reference pose; read the fine LEFT refusal before another edit."""
from pathlib import Path
H=Path(__file__).resolve().parent
s=(H/'build_static_i.py').read_text(encoding='utf-8')
prefix="\nexec(compile(base,str(H/'build_static_a.py'),'exec'))";assert s.count(prefix)==1
insert="""base=base.replace('fresh_end_grip_i','fresh_end_grip_j')
base=base.replace('(35,30,25)','(35,)')
base=base.replace('[(70,12,30),(70,12,-30),(70,12,45),(70,12,-45),(65,12,30),(65,12,-30),(70,18,30),(70,18,-30)]','[(65,12,-30)]')
base=base.replace('(.20,.24,.28)','(.20,)')
old=\"except ArmFitError as e:row['refusals'].append({'side':s,'orbit':orbit,'reason':str(e)})\"
new=\"\"\"except ArmFitError as e:
                            refuse={'side':s,'orbit':orbit,'reason':str(e),'S':list(S),'W':list(Mh.translation)};row['refusals'].append(refuse)
                            if s=='l':
                                E,fit,fine=select_static_fine(solver,s,Mh,guide);refuse['fine']=fine
                                if E is not None:
                                    solver.apply(s,Mh,E);row['arms'][s]={'fit':fit,'orbit':orbit,'S':list(S),'E':list(E),'W':list(Mh.translation),'palm_z':palm};declared[s]=G;found=True;break\"\"\"
assert base.count(old)==1;base=base.replace(old,new)
exec(compile(base,str(H/'build_static_a.py'),'exec'))"""
s=s.replace(prefix,'\n'+insert,1)
exec(compile(s,str(H/'build_static_i.py'),'exec'))
