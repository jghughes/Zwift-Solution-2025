# Arbirary choice. Not a mathematical necessity. An n-parameter formula requires n coordinates. We need three for the sprint curve, two for the others. The desire here is for a reasonable limit
# to ensure meaningfulness. To see the effect of this limit, see def compute_bundle_of_fitted_curves(..) in power_curve_fitting.py and the def export_x_to_y_for_*_modelling(..) in
# class ZwiftPower90DayBestWattsItem(ZwiftIdBase). If you want to want to neutralise a curve as an experiment, reduce the number of coordinates exported to below this limit and the curve will not be
# fitted.
MIN_REQUIRED_COORDINATES = 10

# The meaning and accuracy of power intervals shorter than T(10) are dubious, hence this clamp. It could be argued that T(5) is a more generous choice of clamp. Take your pick.
PEAK_WATTS_CLAMP_ZONE_X_ORD = 10.0
# Durations up to this use the sprint curve (when recommended); longer ones use the CP/W' curve. Anywhere in the range of 10 - 30 seconds is plausable, depending on the athlete. Take your pick.
SPRINT_TO_CP_W_PRIME_HANDOVER_X_ORD = 30.0
# Durations up to this use the CP/W' curve. Anywhere in the range of 3 - 6 minutes is plausable, but 5 - 6 minutes predominates as the empirical breakpoint in ZSUN. Beyond that, most people cannot sustain VO2max and the cp curve is no longer valid.
CP_W_PRIME_TO_ENDURANCE_HANDOVER_X_ORD = 300.0
# An arbitrary but reasonable x value to use for long-range comparisons of curve behaviour.
LONG_RANGE_X_ORD = 3_600
# if RMSE as a percent (using a chosen measure of governing watts as the denominator) is worse/more than this then the curve is considered unacceptable. 5% is tight. 10% is generous. Take your pick.
MAX_ACCEPTABLE_RMSE_PERCENT = 5.0
# In the sprint zone, the key metric is Tau. Published tau is about 50 s (k = 0.020 / s; Sundberg et al. 2017, Bundle et al. 2003) for high-end athletes.
# Tau fits to all ZSUN riders were measured as in the range of 15 - 80 s, with a mode of 45 s, and some outrageous outliers due to poor data.
DEFAULT_RANGE_OF_TAU_TO_EXPLORE: list[float] = [float(tau) for tau in range(15, 80, 5)]
