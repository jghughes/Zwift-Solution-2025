"""
The two machine-specific root folders that every data path in the solution hangs off.

Set the environment variable ZSUN_STUFF_ROOT to relocate everything on another machine.
If it is not set, the original developer-machine location is used.
"""

import os

DEFAULT_STUFF_ROOT = "C:/Users/johng/holding_pen/StuffForZsun"

_stuff_root = os.environ.get("ZSUN_STUFF_ROOT", DEFAULT_STUFF_ROOT).replace("\\", "/").rstrip("/")

DIRPATH_FROM_DAVEK_ROOT = f"{_stuff_root}/!StuffFromDaveK/live_data/"
DIRPATH_STUFF_BY_JGH_ROOT = f"{_stuff_root}/!StuffFromDaveK_byJgh/"
