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
AERO_POSITION_FACTOR_DEFAULT: float = AERO_POSITION_FACTOR_HOODS  # for ZSUN rider calculations, this seems to produce the most sensible results that pass the smell-test.
# AERO_POSITION_FACTOR_DEFAULT = AERO_POSITION_FACTOR_TT # no idea if this is better or worse for iTT since we do not have any benchmarks.

DEFAULT_INTENSITY_FACTOR_FOR_ROUTES_AND_SEGMENTS: float = 1.0  # This is the default intensity factor used for single-rider routes when no specific factor is defined. 1.0 means a 90-day best. 0.9 is practically achievable.

DEFAULT_SLOPE_FOR_ALL_PACELINE_CALCULATIONS_PERCENT: float = 0.0
