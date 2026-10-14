def require_ready(report,candidate_hash):
 assert report['candidate_sha256']==candidate_hash
 assert report['ready_for_visual'] and not report['hard_failures']
 for row in report['actual_surfaces']:
  for key in ['axe_board_pairs','cloth_board_pairs','cloth_axe_pairs']:assert row[key]==0,(key,row['frame'],row[key])
 return True
