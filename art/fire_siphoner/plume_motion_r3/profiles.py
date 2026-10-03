"""Retune the verified native proxy; preserve the real mesh and root fitting."""
from pathlib import Path
import sys
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'transition_cloth_r1'))
import plume_proxy_common as pc

PROFILES={
 'released_tip': {'weights':[1.,1.,.9,.85,.75,.65,.4,.2,.05,0.,0.], 'quality':40,'air_damping':8.,'bending_stiffness':1.,'pin_stiffness':30.},
 'supported_tip': {'weights':[1.,1.,.9,.8,.7,.6,.5,.4,.35,.35,.35], 'quality':40,'air_damping':8.,'bending_stiffness':1.,'pin_stiffness':30.},
 'flexible_tail': {'weights':[1.,1.,.9,.8,.65,.5,.35,.25,.2,.15,.15], 'quality':40,'air_damping':8.,'bending_stiffness':1.,'pin_stiffness':30.},
 'weighted_crest': {'weights':[1.,1.,.95,.9,.85,.8,.75,.7,.65,.65,.65], 'quality':60,'mass':.008,'air_damping':6.,'bending_stiffness':2.,'pin_stiffness':30.},
 'pliant_crest': {'weights':[1.,1.,.9,.85,.8,.75,.7,.65,.6,.6,.6], 'quality':60,'air_damping':6.,'bending_stiffness':.6,'pin_stiffness':30.},
 'anchored_crest': {'weights':[1.,1.,1.,.95,.9,.85,.8,.78,.75,.75,.75], 'quality':60,'mass':.012,'air_damping':6.,'bending_stiffness':2.,'pin_stiffness':30.},
 'bounded_collision': {'weights':[1.,1.,1.,.9,.8,.7,.6,.5,.4,.4,.4], 'quality':40,'mass':.008,'air_damping':8.,'bending_stiffness':2.,'pin_stiffness':30.,'collision_impulse_clamp':.1},
 'low_spring_damping': {'weights':[1.,1.,1.,.9,.85,.8,.75,.7,.6,.6,.6], 'quality':40,'mass':.003,'air_damping':8.,'bending_stiffness':2.,'pin_stiffness':30.,'tension_damping':.5,'compression_damping':.5,'shear_damping':.5,'bending_damping':.5},
 'soft_free_tip': {'weights':[1.,1.,1.,.85,.6,.4,.2,.1,0.,0.,0.], 'quality':30,'mass':.005,'air_damping':4.,'bending_stiffness':.03,'pin_stiffness':30.,'tension_stiffness':15.,'compression_stiffness':15.,'shear_stiffness':10.,'tension_damping':.5,'compression_damping':.5,'shear_damping':.5,'bending_damping':.5},
 'springy_tip': {'weights':[1.,1.,1.,.9,.7,.5,.3,.2,.15,.1,.1], 'quality':30,'mass':.015,'air_damping':4.,'bending_stiffness':.05,'pin_stiffness':20.,'tension_stiffness':15.,'compression_stiffness':15.,'shear_stiffness':10.,'tension_damping':.5,'compression_damping':.5,'shear_damping':.5,'bending_damping':.5}
}

# More native integration substeps for the fastest lateral bash. Same material,
# support, damping, geometry and body motion as the accepted idle/gait profile.
PROFILES['springy_tip_fine']={**PROFILES['springy_tip'],'quality':90}
PROFILES['springy_tip_bash']={**PROFILES['springy_tip'],'quality':60,
 'weights':[1.,1.,1.,.9,.7,.55,.4,.3,.25,.25,.25],'air_damping':6.}
CLIP_PROFILES={'diagonal':'springy_tip_bash'}

def setup(scene,profile):
 values=PROFILES[profile]
 original,sim,cloth,pins,settings,added,ground,collection=pc.setup(scene)
 group=sim.vertex_groups[cloth.settings.vertex_group_mass]
 for row,weight in enumerate(values['weights']):
  group.add(list(range(row*5,row*5+5)),weight,'REPLACE')
 for key,value in values.items():
  if key=='collision_impulse_clamp':
   assert hasattr(cloth.collision_settings,'impulse_clamp')
   cloth.collision_settings.impulse_clamp=value
  elif key!='weights':setattr(cloth.settings,key,value)
 settings.update({key:getattr(cloth.settings,key) for key in values if key not in ('weights','collision_impulse_clamp')})
 settings['collision_impulse_clamp']=cloth.collision_settings.impulse_clamp
 full_rows=[row for row,weight in enumerate(values['weights']) if weight==1.]
 settings.update(profile=profile,proxy_row_weights=values['weights'],proxy_tail_goal=values['weights'][-1],proxy_full_pin_rows=full_rows,proxy_taper_weights={row:weight for row,weight in enumerate(values['weights']) if weight!=1.})
 pins['method']='Unchanged helmet attachment and original detailed roots. Native 11x5 ribbon: rows '+str(full_rows)+' fixed, gradual goal taper toward the free end; no wind/noise.'
 return original,sim,cloth,pins,settings,added,ground,collection
