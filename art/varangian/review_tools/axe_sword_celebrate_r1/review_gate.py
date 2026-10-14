"""Actual saved-report prerequisite shared by the checker and renderer."""
def require_ready(report,candidate_hash):
 if report.get('candidate_sha256')!=candidate_hash:raise ValueError('Candidate/report hash mismatch')
 if report.get('grip_errors'):raise ValueError('Native grasp failed; preserved errors must be resolved before rendering')
 if report.get('source_body_pose_error_max',1)>3e-6 or report.get('normal_hand_basis_error_max',1)>3e-6:raise ValueError('Protected source body/normal hands changed')
 for row in report.get('samples',[]):
  for key in ['actual_axe_surface_crossings','shield_surface_crossings']:
   if any(v for n,v in row.get(key,{}).items() if 'Head' in n or 'Helmet' in n):raise ValueError('Raised prop intersects head/helmet')
 return True
