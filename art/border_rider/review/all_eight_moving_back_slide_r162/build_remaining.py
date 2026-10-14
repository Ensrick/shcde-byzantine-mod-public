"""Run seven separate full protected actions; keep each result/failure distinct."""
import json
from pathlib import Path
O=Path(__file__).resolve().parent;code=compile((O/'native_action.py').read_text(),str(O/'native_action.py'),'exec');results=[]
for index in range(1,8):
    print('## R162 BEGIN',index,flush=True);namespace={'__name__':'__main__','__file__':str(O/'native_action.py'),'ACTION_INDEX':index};exec(code,namespace);audit=namespace['audit'];record=namespace['record'];results.append({'index':index,'id':'moving_aim_'+str(index),'candidate':record['candidate'],'candidate_sha256':record['candidate_sha256'],'numeric_carry_pass':audit['numeric_carry_pass'],'audit':'audit_'+str(index)+'.json','hard_hit_count':len(audit['hard_lance_hits'])});(O/'remaining_results.json').write_text(json.dumps(results,indent=2)+'\n');print('## R162 ACTION COMPLETE',index,audit['numeric_carry_pass'],flush=True)
print('## R162 SEVEN COMPLETE',flush=True)
