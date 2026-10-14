"""One completion predicate for the motion receipt and its regression."""
import math


def complete_motion(deficits, failures, step, mount, ankle, endpoint):
    values = (step, mount, ankle, endpoint)
    return (not deficits and not failures and all(math.isfinite(value) and value >= 0 for value in values)
            and step < 15 and mount < 2e-5 and ankle < 2e-5 and endpoint < 2e-6)
