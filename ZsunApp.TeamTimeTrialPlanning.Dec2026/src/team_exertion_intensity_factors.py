from collections import defaultdict

from paceline_constants import DEFAULT_EXERTION_INTENSITY_FACTOR_LIMIT

# Each team has its own factor depending on the calibre of the team.
_team_exertion_intensity_factors_as_dict: dict[str, float] = defaultdict(
    lambda: DEFAULT_EXERTION_INTENSITY_FACTOR_LIMIT,
    {
        "everybody": 1.0,
        "test": 1.0,
        "giants": 1.0,
        "fire": 1.0,
        "kissed": 1.0,
        "sirius": 1.0,
        "sirius_women": 1.0,
        "betel": 0.90,
        "dome": 1.05,
        "bojo": 1.0,
        "inhibited": 0.95,
        "rangers": 0.95,
        "rangers2026": 0.95,
    },
)


def get_exertion_intensity_factor_for_team(team_nickname: str) -> float:
    if team_nickname in _team_exertion_intensity_factors_as_dict:
        return _team_exertion_intensity_factors_as_dict[team_nickname]
    else:
        raise ValueError(
            f"Team '{team_nickname}' not found. Available teams: {list(_team_exertion_intensity_factors_as_dict.keys())}"
        )
