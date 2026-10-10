"""Selected lower-profile crown, with original lower mail seating protected."""
import numpy as np

def fit(head,helmet,tri,pivot):
 # Winner of crown_fit_search.json, checked against the unchanged real head.
 # No nearest-surface projection: preserves continuous rows of the mail.
 new=helmet.copy();anchor=2.27;scale=.55;xy=.92;xyanchor=2.29;center=np.array([-.004,-.38])
 new[:,2]=helmet[:,2]-(1-scale)*np.maximum(helmet[:,2]-anchor,0)
 fade=np.clip((helmet[:,2]-xyanchor)/.075,0,1);fade=fade*fade*(3-2*fade)
 new[:,:2]=center+(helmet[:,:2]-center)*(1-(1-xy)*fade[:,None])
 return new,new.copy(),{'method':'Source-pinned tapered crown only, no cavity projection','z_anchor':anchor,'z_scale_above_anchor':scale,'xy_scale_upper_crown':xy,'xy_anchor':xyanchor,'xy_fade_m':.075,'crown_center_xy':center.tolist(),'lower_mail_below_z_unchanged':anchor,'highest_point_lowered_m':float(helmet[:,2].max()-new[:,2].max()),'cavity_vertices_adjusted':0}
