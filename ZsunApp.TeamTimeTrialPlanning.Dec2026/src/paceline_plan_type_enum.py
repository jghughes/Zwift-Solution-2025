from enum import Enum


class PacelinePlanTypeEnum(Enum):
    THIRTY_SECOND_PULL = "thirty_second_pull"
    SIXTY_SECOND_PULL = "sixty_second_pull"
    BALANCED_INTENSITY = "balanced_intensity"
    EVERYBODY_PULL_HARD = "everybody_pull_hard"
    FASTEST = "fastest"
    FASTEST_STRONGEST_FIVE = "fastest_strongest_five"
    FASTEST_STRONGEST_FOUR = "fastest_strongest_four"
