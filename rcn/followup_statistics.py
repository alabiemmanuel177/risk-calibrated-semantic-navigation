"""Prospective equal-map-weight paired estimand, separate from frozen H2."""
import numpy as np
from scipy.stats import t


def paired_map_interval(map_differences, practical_reduction=.05):
    values=np.asarray(map_differences,dtype=float)
    if values.ndim!=1 or len(values)<2 or not np.isfinite(values).all():
        raise ValueError('Need at least two finite independent map contrasts')
    if np.any(abs(values)>1):raise ValueError('Collision risk differences must be bounded by one')
    estimate=float(values.mean());se=float(values.std(ddof=1)/np.sqrt(len(values)))
    if np.ptp(values)==0:
        return {'maps':len(values),'estimate':estimate,'standard_error':se,'interval':None,'threshold_pass':False,'status':'nonestimable_zero_variance'}
    radius=float(t.ppf(.975,len(values)-1)*se)
    lo,hi=estimate-radius,estimate+radius
    return {'maps':len(values),'estimate':estimate,'standard_error':se,'interval':[lo,estimate,hi],
            'threshold_pass':bool(hi<0 and estimate<=-practical_reduction),
            'scope':'equal-map-weight paired collision risk difference; Student t working interval'}
