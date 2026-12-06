import copy
import numpy as np

from ...config import TARGET_CLASSES

def apply_scenario(projections, future_years, last_observed_year, scenario):
    if not scenario:
        return projections, False
    shift_pp = float(scenario.get("annual_shift_pp", 0.0) or 0.0)
    source = scenario.get("shift_from")
    target = scenario.get("target_class") or scenario.get("target")
    if not shift_pp or not source or not target or source == target:
        return projections, False
    out = copy.deepcopy(projections)
    clipped = False
    for i, year in enumerate(future_years):
        amount = (shift_pp / 100.0) * max(0, year - last_observed_year)
        for cls, sign in ((target, 1.0), (source, -1.0)):
            out[cls]["estimate"][i] += sign * amount
            if cls == target:
                for key in ("lo80", "hi80", "lo95", "hi95"):
                    out[cls][key][i] += sign * amount
        vals = np.array([out[t]["estimate"][i] for t in TARGET_CLASSES])
        cv = np.clip(vals, 0, 1)
        if not np.allclose(vals, cv): clipped = True
        total = cv.sum()
        if total <= 0:
            cv[:] = 1 / len(TARGET_CLASSES)
        else:
            cv = cv / total
        for j, cls in enumerate(TARGET_CLASSES):
            delta = vals[j] - cv[j]
            out[cls]["estimate"][i] = cv[j]
            for key in ("lo80", "hi80", "lo95", "hi95"):
                out[cls][key][i] = float(np.clip(out[cls][key][i] - delta, 0, 1))
    return out, clipped
