"""Native R56 death reviews; same views and timing as R54/R55."""
import sys
import compose_death_r54 as c
ordinary='ordinary' in sys.argv[1:]
c.OUT=c.REPO/'art/border_rider/review'/('death_spear_settle_r56' if ordinary else 'arrow_size_spear_settle_r56')
if __name__=='__main__':c.main()
