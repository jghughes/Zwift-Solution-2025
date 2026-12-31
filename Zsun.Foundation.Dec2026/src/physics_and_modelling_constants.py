import numpy as np

COEFFICIENT_g: float = 9.81  # gravity (m/s^2)
COEFFICIENT_rho: float = 1.225  # air density at sea level (kg/m^3)
COEFFICIENT_Cd: float = 0.63  # typical for road cyclist - highly debateable - but factorised by the aero factors below
COEFFICIENT_Crr: float = 0.004  # typical for road tires
COEFFICIENT_bike_weight_kg: float = 8.0  # The standard weight of the bike in kilograms.

DEFAULT_RIDER_MASS_KG: float = 60.0  # Used solution-wide when a rider's weight is missing, not positive or not finite.
DEFAULT_RIDER_HEIGHT_CM: float = 120.0  # Used solution-wide when a rider's height is missing, not positive or not finite. Deliberately low: women and kids are small.

# The above coefficients are based on the physics of cycling and take into account various factors such as air resistance, rolling resistance, and gravitational forces. The values are typical for a road cyclist on flat terrain, and they are used in the calculations to estimate the power required to maintain a certain speed. See Zsun01/docs/zwiftinsider_stuff.txt for details of the speeds measured by ZwiftInsider in August 2023 at 300W and 400W. He is 183cm, and 75kg.


AERO_POSITION_FACTOR_HOODS: float = 1.7  # all these aero parameters come from ChatGPT, but i feel this one ties back to what ZwiftInsider used in his individual road tests
AERO_POSITION_FACTOR_TT: float = 1.05
AERO_POSITION_FACTOR_SUPERTUCK: float = 0.75
AERO_POSITION_FACTOR_FULLTUCK: float = 0.55
AERO_POSITION_FACTOR_DEFAULT: float = (
    AERO_POSITION_FACTOR_HOODS  # for Brute, this seems to produce the most sensible results that pass the smell-test.
)
# AERO_POSITION_FACTOR_DEFAULT = AERO_POSITION_FACTOR_TT # no idea if this is better or worse for iTT since we do not have any benchmarks.

DEFAULT_EXERTION_INTENSITY_FACTOR_LIMIT: float = 1.0  # each TTT team has its own factor depending on the calibre of the team. see class RepositoryOfTeamRosters in Zsun01/src/repositories/repository_of_team_rosters.py for details. This is the default factor used in the unliely event that a team does not have a specific factor defined.

DEFAULT_INTENSITY_FACTOR_FOR_ROUTES_AND_SEGMENTS: float = 1.0  # This is the default intensity factor used for single-rider routes when no specific factor is defined. 1.0 means a 90-day best. 0.9 is practically achievable.


DEFAULT_SLOPE_FOR_ALL_PACELINE_CALCULATIONS_PC: float = 0.0

POWER_CURVE_IN_PACELINE = np.array(
    [400, 309, 277, 268, 261, 255, 250, 245], dtype=np.float64
)  # For all the details of the studies done by Zwift Insider see:- https://zwiftinsider.com/tt-drafting-pd41/ and https://zwiftinsider.com/road-bike-drafting-pd41/ These are summarised in docs/zwiftinsider_stuff.txt. The tests were done in August 2023, measuring Pack Dynamics 4.1. Tests were done in an isolated event on Watopias Tempus Fugit route because its the flattest on Zwift and has a timed section (Fuego Flats Reverse, 7.1km long) which could be used to measure the speeds of each test formation precisely. Zwift Insider did a pair of tests - pulling at 300W and 400W respectively. They produced near identical results in terms of percentage saving in the draft. The curve I chose is the TTT curve for pulling @400W for 46.47 kph.

ALLOWED_PULL_DURATIONS_SECONDS: list[float] = [
    0.0,
    30.0,
    60.0,
    120.0,
    180.0,
    240.0,
]  # NB. the elements MUST BE IN ASCENDING ORDER otherwise the algorithms will not work correctly. The list can be truncated to reduce compute time,maybe to handle larger groups of riders for example, but THE VALUES OF THE ELEMENTS ARE FIXED, they MUST NOT BE CHANGED otherwise the algorithms will generate nonesense. The values in this array map to the code in RiderComputeItem.get_repeatable_pull_watts(..), which in turn maps to the values of RiderComputeItem.get_repeatable_30sec_pull_watts(), RiderComputeItem.get_repeatable_1_minute_pull_watts(), RiderComputeItem.get_repeatable_2_minute_pull_watts(), RiderComputeItem.get_repeatable_3_minute_pull_watts(), and RiderComputeItem.get_repeatable_4_minute_pull_watts(). These methods are where the magic of curve-fitting comes together with the empirical experience of DaveK as a regular TTT racer. Each method is based parameters for what DaveK feels he can achieve in terms of repeated efforts and over/under intervals in a race. Assuming 8 riders, I recommend max 6 allowed pull durations, otherwise the solution space becomes too large and the algorithm takes too long to compute (more than a minute). The pull durations are in seconds, and each is the time a rider spends at the front of the paceline during a ride. The first element (0.0) is included to represent the case where a rider does not take a pull. The functions affected by ALLOWED_PULL_DURATIONS_SECONDS produce the Cartesian product of the allowed pull durations for each rider. For n riders and k allowed pull durations, it generates k^n possible rotation sequences. Each row in the returned array is a rotation sequence: one pull duration per rider, in paceline order. For instance, 6 allowed pull durations and eight riders generates 6^8 = 1,679,616 possible rotation sequences. This is a large number, but it is manageable for the algorithm to process within a reasonable time frame, especially with the solution-space pruning applied prior to compute expensive processing. Pruning itself is compute intense, but much less intense than subsequent processing.

SERIAL_TO_PARALLEL_PROCESSING_THRESHOLD = 512  # Below this threshold, serial-processing is faster than parallel-processing.Above this threshold, parallel-processing is faster. The threshold is empirically determined and might be different on different machines with different number physicaland virtual cores. It was determined by benchmarking the serial and parallel algorithms in paceline_plan_search_formulae.py.

ROTATION_SEQUENCE_UNIVERSE_SIZE_PRUNING_GOAL = 1000  # Emprically researched by benchmarking paceline_plan_search_formulae.py. The sweet zone is 1,000 - 2,500, which keeps compute time within a 7 - 14sec time-frame for up to 6 riders. This constant is an aspirational target. If the search space is smaller than 1,000, we do not prune it. We use brute force to analyse and solve the search space without compromise. If the search space is more than 1,000, we throw the pruning algorithm at it. The algorithm breaks as soon as the pruned space dips below 1,000. if the algorithm goes all the way and the search space is still more than 1,000, that's the end of the story. We analyse the space that remains, no matter how time-consuming. The Cartesian cross product of eight riders and seven allowed pull durations generates a search space of 5.76 million which takes literally days to compute. The algorithm prunes this down to 3,003 which is manageable (39sec compute time).

# Arbirary choice. Not a mathematical necessity. An n-parameter formula requires n coordinates. We need three for the sprint curve, two for the others. The desire here is for a reasonable limit
# to ensure meaningfulness. To see the effect of this limit, see def compute_bundle_of_fitted_curves(..) in power_curve_fitting.py and the def export_x_y_ordinates_for_*_modelling(..) in
# class ZwiftPower90DayBestWattsItem(ZwiftIdBase). If you want to want to neutralise a curve as an experiment, reduce the number of coordinates exported to below this limit and the curve will not be
# fitted.
MIN_REQUIRED_COORDINATES = 10

# The meaning and accuracy of power intervals shorter than T(10) are dubious, hence this clamp. It could be argued that T(5) is a more generous choice of clamp. Take your pick.
PEAK_WATTS_CLAMP_ZONE_X_ORD = 10.0
# Durations up to this use the sprint curve (when recommended); longer ones use the CP/W' curve. Anywhere in the range of 10 - 30 seconds is plausable, depending on the athlete. Take your pick.
SPRINT_TO_CP_W_PRIME_HANDOVER_X_ORD = 30.0
# Durations up to this use the CP/W' curve. Anywhere in the range of 3 - 6 minutes is plausable, but 5 - 6 minutes predominates as the empirical breakpoint in ZSUN. Beyond that, most people cannot sustain VO2max and the cp curve is no longer valid.
CP_W_PRIME_TO_ENDURANCE_HANDOVER_X_ORD = 300.0
# An arbitrary but reasonable x-ordinate to use for long-range comparisons of curve behaviour.
LONG_RANGE_X_ORD = 3_600
# if RMSE as a percent (using a chosen measure of governing watts as the denominator) is worse/more than this then the curve is considered unacceptable. 5% is tight. 10% is generous. Take your pick.
MAX_ACCEPTABLE_RMSE_PERCENT = 5.0
# In the sprint zone, the key metric is Tau. Published tau is about 50 s (k = 0.020 / s; Sundberg et al. 2017, Bundle et al. 2003) for high-end athletes.
# Tau fits to all ZSUN riders were measured as in the range of 15 - 80 s, with a mode of 45 s, and some outrageous outliers due to poor data.
DEFAULT_RANGE_OF_TAU_TO_EXPLORE: list[float] = [float(tau) for tau in range(15, 80, 5)]
