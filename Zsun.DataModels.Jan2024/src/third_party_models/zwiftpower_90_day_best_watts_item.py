from collections.abc import Sequence
from dataclasses import dataclass

from power_curve_fitting_constants import MIN_REQUIRED_COORDINATES
from zwift_id_base import ZwiftIdBase
from zwiftpower_90_day_best_watts_dto import ZwiftPower90DayBestWattsDTO
from zwiftpower_graph_watts_dto import EffortDTO, ZwiftPowerGraphWattsDTO

# Note: this domain object is very specific to the way we are modeling the 90-day best power data
# from ZwiftPower. It is not a general-purpose domain object that could be used in other contexts.

# The key into the "efforts" dictionary of a ZwiftPower graph file, selecting which window of best-power
# data is deserialised by from_zwiftpower_graph_watts_dto and named in the labels and messages of the
# layers above. Valid values: "90days" or "30days". Changing it changes the data the whole pipeline uses.
SELECTED_ZWIFTPOWER_GRAPH_WINDOW_KEY = "90days"


@dataclass
class EffortItem:
    x_seconds: int = 0  # x-coordinate (must be int for dict key)
    y_watts: float = 0.0  # y-coordinate

    @staticmethod
    def from_data_transfer_object(dto: EffortDTO | None) -> "EffortItem":
        if dto is None:
            return EffortItem()
        # fmt: off
        return EffortItem(
            x_seconds = dto.x_seconds or 0,
            y_watts   = float(dto.y_watts or 0),  # Cast y_watts to float
        )
        # fmt: on

    @staticmethod
    def to_data_transfer_object(item: "EffortItem | None") -> EffortDTO:
        if item is None:
            return EffortDTO()
        # fmt: off
        return EffortDTO(
            x_seconds = item.x_seconds,
            y_watts   = round(item.y_watts),  # Round y_watts back to int
        )
        # fmt: on

    @staticmethod
    def to_data_transfer_objects(items: Sequence["EffortItem | None"] | None) -> list[EffortDTO]:
        if items is None:
            return []
        return [EffortItem.to_data_transfer_object(item) for item in items if item is not None]

    @staticmethod
    def from_data_transfer_objects(dtos: Sequence[EffortDTO | None] | None) -> list["EffortItem"]:
        if dtos is None:
            return []
        return [EffortItem.from_data_transfer_object(dto) for dto in dtos if dto is not None]


@dataclass
class ZwiftPower90DayBestWattsItem(ZwiftIdBase):
    """
    A data class representing a Zwift rider's 90-day best
    power data obtained from ZwiftPower.

    Attributes:
        best_power_<N>s_watts : float  90-day best power values for various durations in seconds.
    """

    best_power_1s_watts: float = 0.0
    best_power_2s_watts: float = 0.0
    best_power_3s_watts: float = 0.0
    best_power_4s_watts: float = 0.0
    best_power_5s_watts: float = 0.0
    best_power_6s_watts: float = 0.0
    best_power_7s_watts: float = 0.0
    best_power_8s_watts: float = 0.0
    best_power_9s_watts: float = 0.0
    best_power_10s_watts: float = 0.0
    best_power_11s_watts: float = 0.0
    best_power_12s_watts: float = 0.0
    best_power_13s_watts: float = 0.0
    best_power_14s_watts: float = 0.0
    best_power_15s_watts: float = 0.0
    best_power_16s_watts: float = 0.0
    best_power_17s_watts: float = 0.0
    best_power_18s_watts: float = 0.0
    best_power_19s_watts: float = 0.0
    best_power_20s_watts: float = 0.0
    best_power_21s_watts: float = 0.0
    best_power_22s_watts: float = 0.0
    best_power_23s_watts: float = 0.0
    best_power_24s_watts: float = 0.0
    best_power_25s_watts: float = 0.0
    best_power_26s_watts: float = 0.0
    best_power_27s_watts: float = 0.0
    best_power_28s_watts: float = 0.0
    best_power_29s_watts: float = 0.0
    best_power_30s_watts: float = 0.0
    best_power_35s_watts: float = 0.0
    best_power_40s_watts: float = 0.0
    best_power_45s_watts: float = 0.0
    best_power_50s_watts: float = 0.0
    best_power_55s_watts: float = 0.0
    best_power_60s_watts: float = 0.0
    best_power_70s_watts: float = 0.0
    best_power_80s_watts: float = 0.0
    best_power_90s_watts: float = 0.0
    best_power_100s_watts: float = 0.0
    best_power_110s_watts: float = 0.0
    best_power_120s_watts: float = 0.0
    best_power_150s_watts: float = 0.0
    best_power_180s_watts: float = 0.0
    best_power_210s_watts: float = 0.0
    best_power_240s_watts: float = 0.0
    best_power_270s_watts: float = 0.0
    best_power_300s_watts: float = 0.0
    best_power_330s_watts: float = 0.0
    best_power_360s_watts: float = 0.0
    best_power_390s_watts: float = 0.0
    best_power_420s_watts: float = 0.0
    best_power_450s_watts: float = 0.0
    best_power_480s_watts: float = 0.0
    best_power_510s_watts: float = 0.0
    best_power_540s_watts: float = 0.0
    best_power_570s_watts: float = 0.0
    best_power_600s_watts: float = 0.0
    best_power_660s_watts: float = 0.0
    best_power_720s_watts: float = 0.0
    best_power_780s_watts: float = 0.0
    best_power_840s_watts: float = 0.0
    best_power_900s_watts: float = 0.0
    best_power_960s_watts: float = 0.0
    best_power_1020s_watts: float = 0.0
    best_power_1080s_watts: float = 0.0
    best_power_1140s_watts: float = 0.0
    best_power_1200s_watts: float = 0.0
    best_power_1320s_watts: float = 0.0
    best_power_1440s_watts: float = 0.0
    best_power_1560s_watts: float = 0.0
    best_power_1680s_watts: float = 0.0
    best_power_1800s_watts: float = 0.0
    best_power_1920s_watts: float = 0.0
    best_power_2040s_watts: float = 0.0
    best_power_2160s_watts: float = 0.0
    best_power_2280s_watts: float = 0.0
    best_power_2400s_watts: float = 0.0
    best_power_2520s_watts: float = 0.0
    best_power_2640s_watts: float = 0.0
    best_power_2760s_watts: float = 0.0
    best_power_2880s_watts: float = 0.0
    best_power_3000s_watts: float = 0.0
    best_power_3120s_watts: float = 0.0
    best_power_3240s_watts: float = 0.0
    best_power_3360s_watts: float = 0.0
    best_power_3480s_watts: float = 0.0
    best_power_3600s_watts: float = 0.0
    best_power_3900s_watts: float = 0.0
    best_power_4200s_watts: float = 0.0
    best_power_4500s_watts: float = 0.0
    best_power_4800s_watts: float = 0.0
    best_power_5100s_watts: float = 0.0
    best_power_5400s_watts: float = 0.0
    best_power_5700s_watts: float = 0.0
    best_power_6000s_watts: float = 0.0
    best_power_6300s_watts: float = 0.0
    best_power_6600s_watts: float = 0.0
    best_power_7200s_watts: float = 0.0

    @classmethod
    def export_all_x_values(cls) -> list[int]:
        """
        Returns a list of x_seconds values for the critical power data.
        The x_seconds values correspond to the time intervals for which
        critical power data is theoretically available.
        Returns:
            [int]: A list of x_seconds values (time intervals in seconds).
        """
        answer: list[int] = [
            1,
            2,
            3,
            4,
            5,
            6,
            7,
            8,
            9,
            10,
            11,
            12,
            13,
            14,
            15,
            16,
            17,
            18,
            19,
            20,
            21,
            22,
            23,
            24,
            25,
            26,
            27,
            28,
            29,
            30,
            35,
            40,
            45,
            50,
            55,
            60,
            70,
            80,
            90,
            100,
            110,
            120,
            150,
            180,
            210,
            240,
            270,
            300,
            330,
            360,
            390,
            420,
            450,
            480,
            510,
            540,
            570,
            600,
            660,
            720,
            780,
            840,
            900,
            960,
            1020,
            1080,
            1140,
            1200,
            1320,
            1440,
            1560,
            1680,
            1800,
            1920,
            2040,
            2160,
            2280,
            2400,
            2520,
            2640,
            2760,
            2880,
            3000,
            3120,
            3240,
            3360,
            3480,
            3600,
            3900,
            4200,
            4500,
            4800,
            5100,
            5400,
            5700,
            6000,
            6300,
            6600,
            7200,
        ]
        return answer

    def export_all_x_to_y(self) -> dict[int, float]:
        """
        Map each attribute to a dictionary entry where the key is the number of seconds
        corresponding to the attribute name and the value is the attribute's value.

        Returns:
            dict[int, float]: A dictionary mapping attribute names to (int, float) values.
        """
        answer: dict[int, float] = {
            1: self.best_power_1s_watts,
            2: self.best_power_2s_watts,
            3: self.best_power_3s_watts,
            4: self.best_power_4s_watts,
            5: self.best_power_5s_watts,
            6: self.best_power_6s_watts,
            7: self.best_power_7s_watts,
            8: self.best_power_8s_watts,
            9: self.best_power_9s_watts,
            10: self.best_power_10s_watts,
            11: self.best_power_11s_watts,
            12: self.best_power_12s_watts,
            13: self.best_power_13s_watts,
            14: self.best_power_14s_watts,
            15: self.best_power_15s_watts,
            16: self.best_power_16s_watts,
            17: self.best_power_17s_watts,
            18: self.best_power_18s_watts,
            19: self.best_power_19s_watts,
            20: self.best_power_20s_watts,
            21: self.best_power_21s_watts,
            22: self.best_power_22s_watts,
            23: self.best_power_23s_watts,
            24: self.best_power_24s_watts,
            25: self.best_power_25s_watts,
            26: self.best_power_26s_watts,
            27: self.best_power_27s_watts,
            28: self.best_power_28s_watts,
            29: self.best_power_29s_watts,
            30: self.best_power_30s_watts,
            35: self.best_power_35s_watts,
            40: self.best_power_40s_watts,
            45: self.best_power_45s_watts,
            50: self.best_power_50s_watts,
            55: self.best_power_55s_watts,
            60: self.best_power_60s_watts,
            70: self.best_power_70s_watts,
            80: self.best_power_80s_watts,
            90: self.best_power_90s_watts,
            100: self.best_power_100s_watts,
            110: self.best_power_110s_watts,
            120: self.best_power_120s_watts,
            150: self.best_power_150s_watts,
            180: self.best_power_180s_watts,
            210: self.best_power_210s_watts,
            240: self.best_power_240s_watts,
            270: self.best_power_270s_watts,
            300: self.best_power_300s_watts,
            330: self.best_power_330s_watts,
            360: self.best_power_360s_watts,
            390: self.best_power_390s_watts,
            420: self.best_power_420s_watts,
            450: self.best_power_450s_watts,
            480: self.best_power_480s_watts,
            510: self.best_power_510s_watts,
            540: self.best_power_540s_watts,
            570: self.best_power_570s_watts,
            600: self.best_power_600s_watts,
            660: self.best_power_660s_watts,
            720: self.best_power_720s_watts,
            780: self.best_power_780s_watts,
            840: self.best_power_840s_watts,
            900: self.best_power_900s_watts,
            960: self.best_power_960s_watts,
            1020: self.best_power_1020s_watts,
            1080: self.best_power_1080s_watts,
            1140: self.best_power_1140s_watts,
            1200: self.best_power_1200s_watts,
            1320: self.best_power_1320s_watts,
            1440: self.best_power_1440s_watts,
            1560: self.best_power_1560s_watts,
            1680: self.best_power_1680s_watts,
            1800: self.best_power_1800s_watts,
            1920: self.best_power_1920s_watts,
            2040: self.best_power_2040s_watts,
            2160: self.best_power_2160s_watts,
            2280: self.best_power_2280s_watts,
            2400: self.best_power_2400s_watts,
            2520: self.best_power_2520s_watts,
            2640: self.best_power_2640s_watts,
            2760: self.best_power_2760s_watts,
            2880: self.best_power_2880s_watts,
            3000: self.best_power_3000s_watts,
            3120: self.best_power_3120s_watts,
            3240: self.best_power_3240s_watts,
            3360: self.best_power_3360s_watts,
            3480: self.best_power_3480s_watts,
            3600: self.best_power_3600s_watts,
            3900: self.best_power_3900s_watts,
            4200: self.best_power_4200s_watts,
            4500: self.best_power_4500s_watts,
            4800: self.best_power_4800s_watts,
            5100: self.best_power_5100s_watts,
            5400: self.best_power_5400s_watts,
            5700: self.best_power_5700s_watts,
            6000: self.best_power_6000s_watts,
            6300: self.best_power_6300s_watts,
            6600: self.best_power_6600s_watts,
            7200: self.best_power_7200s_watts,
        }

        # Filter out zero values (because they amount to invalid datapoints)
        answer = {k: v for k, v in answer.items() if v != 0}

        # Sort by key (if the dictionary is not empty)
        if answer:
            answer = dict(sorted(answer.items(), key=lambda item: item[0]))

        return answer

    def export_x_to_y_for_sprint_modelling(self) -> dict[int, float]:
        """
        In the sprint zone, an athlete's sprint is dominated by anaerobic
        and neuromuscular factors. The sport science literature suggests
        that the exponential fatigue formula is a good fit for sprint durations.
        There is no clarity on the operational range of the fit i.e.
        the range of the sprint zone. Is it 10, 20, or 30 s?

        The challenge is to select a sample of Zwiftpower x values that do the fit well
        in the target zone. The key parameter in the formula is Tau, the downward sloping
        coefficient of the rapid rate of decline of power.

        With a sample range of only 5 - 30 s x values the asymptote of the y values
        is unreliable, and this is an important consideration.

        Map each datapoint to a dictionary entry where the key is the number of seconds
        corresponding to the attribute name and the value is the attribute's value.

        MIN_REQUIRED_COORDINATES is a constant that defines the minimum number of coordinates required.
        for a meaningful curve fit. If and when you retune the selected x values here, there must
        always be at least MIN_REQUIRED_COORDINATES.

        Returns:
            dict[int, float]: A dictionary mapping attribute names to (int, float) values.
        """

        answer: dict[int, float] = {
            # 1: self.best_power_1s_watts,
            # 2: self.best_power_2s_watts,
            # 3: self.best_power_3s_watts,
            # 4: self.best_power_4s_watts,
            5: self.best_power_5s_watts,
            # 6: self.best_power_6s_watts,
            # 7: self.best_power_7s_watts,
            # 8: self.best_power_8s_watts,
            # 9: self.best_power_9s_watts,
            10: self.best_power_10s_watts,
            # 11: self.best_power_11s_watts,
            # 12: self.best_power_12s_watts,
            # 13: self.best_power_13s_watts,
            # 14: self.best_power_14s_watts,
            15: self.best_power_15s_watts,
            # 16: self.best_power_16s_watts,
            # 17: self.best_power_17s_watts,
            # 18: self.best_power_18s_watts,
            # 19: self.best_power_19s_watts,
            20: self.best_power_20s_watts,
            # 21: self.best_power_21s_watts,
            # 22: self.best_power_22s_watts,
            # 23: self.best_power_23s_watts,
            # 24: self.best_power_24s_watts,
            25: self.best_power_25s_watts,
            # 26: self.best_power_26s_watts,
            # 27: self.best_power_27s_watts,
            # 28: self.best_power_28s_watts,
            # 29: self.best_power_29s_watts,
            30: self.best_power_30s_watts,
            35: self.best_power_35s_watts,
            40: self.best_power_40s_watts,
            45: self.best_power_45s_watts,
            50: self.best_power_50s_watts,
            55: self.best_power_55s_watts,
            60: self.best_power_60s_watts,
            # 70: self.best_power_70s_watts,
            # 80: self.best_power_80s_watts,
            # 90: self.best_power_90s_watts,
            # 100: self.best_power_100s_watts,
            # 110: self.best_power_110s_watts,
            # 120: self.best_power_120s_watts,
            # # 150: self.best_power_150s_watts,
            # 180: self.best_power_180s_watts,
            # # 210: self.best_power_210s_watts,
            # 240: self.best_power_240s_watts,
            # # 270: self.best_power_270s_watts,
            # 300: self.best_power_300s_watts,
            # # 330: self.best_power_330s_watts,
            # 360: self.best_power_360s_watts,
            # # 390: self.best_power_390s_watts,
            # 420: self.best_power_420s_watts,
            # # 450: self.best_power_450s_watts,
            # 480: self.best_power_480s_watts,
            # # 510: self.best_power_510s_watts,
            # 540: self.best_power_540s_watts,
            # # 570: self.best_power_570s_watts,
            # 600: self.best_power_600s_watts,
            # # 660: self.best_power_660s_watts,
            # 720: self.best_power_720s_watts,
            # 780: self.best_power_780s_watts,
            # 840: self.best_power_840s_watts,
            # 900: self.best_power_900s_watts,
            # 960: self.best_power_960s_watts,
            # 1020: self.best_power_1020s_watts,
            # 1080: self.best_power_1080s_watts,
            # 1140: self.best_power_1140s_watts,
            # 1200: self.best_power_1200s_watts,
            # 1320: self.best_power_1320s_watts,
            # 1440: self.best_power_1440s_watts,
            # 1560: self.best_power_1560s_watts,
            # 1680: self.best_power_1680s_watts,
            # 1800: self.best_power_1800s_watts,
            # 1920: self.best_power_1920s_watts,
            # 2040: self.best_power_2040s_watts,
            # 2160: self.best_power_2160s_watts,
            # 2280: self.best_power_2280s_watts,
            # 2400: self.best_power_2400s_watts,
            # 2520: self.best_power_2520s_watts,
            # 2640: self.best_power_2640s_watts,
            # 2760: self.best_power_2760s_watts,
            # 2880: self.best_power_2880s_watts,
            # 3000: self.best_power_3000s_watts,
            # 3120: self.best_power_3120s_watts,
            # 3240: self.best_power_3240s_watts,
            # 3360: self.best_power_3360s_watts,
            # 3480: self.best_power_3480s_watts,
            # 3600: self.best_power_3600s_watts,
            # 3900: self.best_power_3900s_watts,
            # 4200: self.best_power_4200s_watts,
            # 4500: self.best_power_4500s_watts,
            # 4800: self.best_power_4800s_watts,
            # 5100: self.best_power_5100s_watts,
            # 5400: self.best_power_5400s_watts,
            # 5700: self.best_power_5700s_watts,
            # 6000: self.best_power_6000s_watts,
            # 6300: self.best_power_6300s_watts,
            # 6600: self.best_power_6600s_watts,
            # 7200: self.best_power_7200s_watts,
        }

        if len(answer) < MIN_REQUIRED_COORDINATES:
            raise ValueError(
                f"Insufficient coordinates for sprint modelling. Required: {MIN_REQUIRED_COORDINATES}, Found: {len(answer)}."
                f"This is a coding error. Please ensure that the export_x_to_y_for_sprint_modelling."
                f"method returns at least {MIN_REQUIRED_COORDINATES} coordinates."
            )

        # Filter out zero values (because they amount to invalid datapoints)
        answer = {k: v for k, v in answer.items() if v != 0}

        # Sort by key (if the dictionary is not empty)
        if answer:
            answer = dict(sorted(answer.items(), key=lambda item: item[0]))

        return answer

    def export_x_to_y_for_cp_w_prime_modelling(self) -> dict[int, float]:
        """
        The standard test for critcal power and work in sports science is a 3 minute test to collapse.
        There is no clarity on the operational range of the fit i.e. the range of the CP/W' model.
        Is it 3, 5, or more minutes? Take your pick.

        Map each attribute to a dictionary entry where the key is the number of seconds
        corresponding to the attribute name and the value is the attribute's value.

        MIN_REQUIRED_COORDINATES is a constant that defines the minimum number of coordinates required.
        for a meaningful curve fit. If and when you retune the selected x values here, there must
        always be at least MIN_REQUIRED_COORDINATES.

        Returns:
            dict[int, float]: A dictionary mapping attribute names to (int, float) values.
        """

        answer: dict[int, float] = {
            # 1: self.best_power_1s_watts,
            # 2: self.best_power_2s_watts,
            # 3: self.best_power_3s_watts,
            # 4: self.best_power_4s_watts, #old limit
            # 5: self.best_power_5s_watts,
            # 6: self.best_power_6s_watts,
            # 7: self.best_power_7s_watts,
            # 8: self.best_power_8s_watts,
            # 9: self.best_power_9s_watts,
            # 10: self.best_power_10s_watts,
            # 11: self.best_power_11s_watts,
            # 12: self.best_power_12s_watts,
            # 13: self.best_power_13s_watts,
            # 14: self.best_power_14s_watts,  # new limit
            # 15: self.best_power_15s_watts,
            # 16: self.best_power_16s_watts,
            # 17: self.best_power_17s_watts,
            # 18: self.best_power_18s_watts,
            # 19: self.best_power_19s_watts,
            # 20: self.best_power_20s_watts,
            # 21: self.best_power_21s_watts,
            # 22: self.best_power_22s_watts,
            # 23: self.best_power_23s_watts,
            # 24: self.best_power_24s_watts,
            # 25: self.best_power_25s_watts,
            # 26: self.best_power_26s_watts,
            # 27: self.best_power_27s_watts,
            # 28: self.best_power_28s_watts,
            # 29: self.best_power_29s_watts,
            # 30: self.best_power_30s_watts,
            # 35: self.best_power_35s_watts,
            # 40: self.best_power_40s_watts,
            # 45: self.best_power_45s_watts,
            # 50: self.best_power_50s_watts,
            # 55: self.best_power_55s_watts,
            60: self.best_power_60s_watts,
            70: self.best_power_70s_watts,
            80: self.best_power_80s_watts,
            90: self.best_power_90s_watts,
            100: self.best_power_100s_watts,
            110: self.best_power_110s_watts,
            120: self.best_power_120s_watts,
            150: self.best_power_150s_watts,
            180: self.best_power_180s_watts,
            210: self.best_power_210s_watts,
            240: self.best_power_240s_watts,
            270: self.best_power_270s_watts,
            300: self.best_power_300s_watts,
            # 330: self.best_power_330s_watts,
            # 360: self.best_power_360s_watts,
            # 390: self.best_power_390s_watts,
            # 420: self.best_power_420s_watts,
            # 450: self.best_power_450s_watts,
            # 480: self.best_power_480s_watts,
            # # 510: self.best_power_510s_watts,
            # # 540: self.best_power_540s_watts,
            # # 570: self.best_power_570s_watts,
            # # 600: self.best_power_600s_watts,
            # 660: self.best_power_660s_watts,
            # 720: self.best_power_720s_watts,
            # 780: self.best_power_780s_watts,
            # 840: self.best_power_840s_watts,
            # 900: self.best_power_900s_watts,
            # 960: self.best_power_960s_watts,
            # 1020: self.best_power_1020s_watts,
            # 1080: self.best_power_1080s_watts,
            # 1140: self.best_power_1140s_watts,
            # 1200: self.best_power_1200s_watts,
            # 1320: self.best_power_1320s_watts,
            # 1440: self.best_power_1440s_watts,
            # 1560: self.best_power_1560s_watts,
            # 1680: self.best_power_1680s_watts,
            # 1800: self.best_power_1800s_watts,
            # 1920: self.best_power_1920s_watts,
            # 2040: self.best_power_2040s_watts,
            # 2160: self.best_power_2160s_watts,
            # 2280: self.best_power_2280s_watts,
            # 2400: self.best_power_2400s_watts,
            # 2520: self.best_power_2520s_watts,
            # 2640: self.best_power_2640s_watts,
            # 2760: self.best_power_2760s_watts,
            # 2880: self.best_power_2880s_watts,
            # 3000: self.best_power_3000s_watts,
            # 3120: self.best_power_3120s_watts,
            # 3240: self.best_power_3240s_watts,
            # 3360: self.best_power_3360s_watts,
            # 3480: self.best_power_3480s_watts,
            # 3600: self.best_power_3600s_watts,
            # 3900: self.best_power_3900s_watts,
            # 4200: self.best_power_4200s_watts,
            # 4500: self.best_power_4500s_watts,
            # 4800: self.best_power_4800s_watts,
            # 5100: self.best_power_5100s_watts,
            # 5400: self.best_power_5400s_watts,
            # 5700: self.best_power_5700s_watts,
            # 6000: self.best_power_6000s_watts,
            # 6300: self.best_power_6300s_watts,
            # 6600: self.best_power_6600s_watts,
            # 7200: self.best_power_7200s_watts,
        }

        if len(answer) < MIN_REQUIRED_COORDINATES:
            raise ValueError(
                f"Insufficient coordinates for cp-w' modelling. Required: {MIN_REQUIRED_COORDINATES}, Found: {len(answer)}."
                f"This is a coding error. Please ensure that the export_x_to_y_for_sprint_modelling."
                f"method returns at least {MIN_REQUIRED_COORDINATES} coordinates."
            )

        # Filter out zero values (because they amount to invalid datapoints)
        answer = {k: v for k, v in answer.items() if v != 0}

        # Sort by key (if the dictionary is not empty)
        if answer:
            answer = dict(sorted(answer.items(), key=lambda item: item[0]))

        return answer

    def export_x_to_y_for_endurance_modelling(self) -> dict[int, float]:
        """
        There is no physiological basis for the endurance model, but it is a
        simple model that sports science literature refers to. There is no
        specificity on its operational range. Choosing the range and density
        of the sample points is a matter of judgement and trial and error.
        You can see the range I arrived at in the range below. My hope is that
        the model does a decent job for most people in the 10 - 60 minute range.

        Map each datapoint to a dictionary entry where the key is the number of seconds
        corresponding to the attribute name and the value is the attribute's value.

        MIN_REQUIRED_COORDINATES is a constant that defines the minimum number of coordinates required.
        for a meaningful curve fit. If and when you retune the selected x values here, there must
        always be at least MIN_REQUIRED_COORDINATES.

        Returns:
            dict[int, float]: A dictionary mapping attribute names to (int, float) values.
        """

        answer: dict[int, float] = {
            # 1: self.best_power_1s_watts,
            # 2: self.best_power_2s_watts,
            # 3: self.best_power_3s_watts,
            # 4: self.best_power_4s_watts,
            # 5: self.best_power_5s_watts,
            # 6: self.best_power_6s_watts,
            # 7: self.best_power_7s_watts,
            # 8: self.best_power_8s_watts,
            # 9: self.best_power_9s_watts,
            # 10: self.best_power_10s_watts,
            # 11: self.best_power_11s_watts,
            # 12: self.best_power_12s_watts,
            # 13: self.best_power_13s_watts,
            # 14: self.best_power_14s_watts,
            # # 15: self.best_power_15s_watts,
            # 16: self.best_power_16s_watts,
            # 17: self.best_power_17s_watts,
            # 18: self.best_power_18s_watts,
            # 19: self.best_power_19s_watts,
            # 20: self.best_power_20s_watts,
            # 21: self.best_power_21s_watts,
            # 22: self.best_power_22s_watts,
            # 23: self.best_power_23s_watts,
            # 24: self.best_power_24s_watts,
            # 25: self.best_power_25s_watts,
            # 26: self.best_power_26s_watts,
            # 27: self.best_power_27s_watts,
            # 28: self.best_power_28s_watts,
            # 29: self.best_power_29s_watts,
            # 30: self.best_power_30s_watts,
            # 35: self.best_power_35s_watts,
            # 40: self.best_power_40s_watts,
            # 45: self.best_power_45s_watts,
            # 50: self.best_power_50s_watts,
            # 55: self.best_power_55s_watts,
            # 60: self.best_power_60s_watts,
            # 70: self.best_power_70s_watts,
            # 80: self.best_power_80s_watts,
            # 90: self.best_power_90s_watts,
            # 100: self.best_power_100s_watts,
            # 110: self.best_power_110s_watts,
            # 120: self.best_power_120s_watts,
            # 150: self.best_power_150s_watts,
            # 180: self.best_power_180s_watts,
            # 210: self.best_power_210s_watts,
            # 240: self.best_power_240s_watts,
            # 270: self.best_power_270s_watts,
            # 300: self.best_power_300s_watts,
            # 330: self.best_power_330s_watts,
            # 360: self.best_power_360s_watts,
            # 390: self.best_power_390s_watts,
            # 420: self.best_power_420s_watts,
            # 450: self.best_power_450s_watts,
            # 480: self.best_power_480s_watts,
            # 510: self.best_power_510s_watts,
            # 540: self.best_power_540s_watts,
            # 570: self.best_power_570s_watts,
            600: self.best_power_600s_watts,
            660: self.best_power_660s_watts,
            720: self.best_power_720s_watts,
            780: self.best_power_780s_watts,
            840: self.best_power_840s_watts,
            900: self.best_power_900s_watts,
            960: self.best_power_960s_watts,
            1020: self.best_power_1020s_watts,
            1080: self.best_power_1080s_watts,
            1140: self.best_power_1140s_watts,
            1200: self.best_power_1200s_watts,
            1320: self.best_power_1320s_watts,
            1440: self.best_power_1440s_watts,
            1560: self.best_power_1560s_watts,
            1680: self.best_power_1680s_watts,
            1800: self.best_power_1800s_watts,
            1920: self.best_power_1920s_watts,
            2040: self.best_power_2040s_watts,
            2160: self.best_power_2160s_watts,
            2280: self.best_power_2280s_watts,
            2400: self.best_power_2400s_watts,
            # 2520: self.best_power_2520s_watts,
            # 2640: self.best_power_2640s_watts,
            # 2760: self.best_power_2760s_watts,
            # 2880: self.best_power_2880s_watts,
            # 3000: self.best_power_3000s_watts,
            # 3120: self.best_power_3120s_watts,
            # 3240: self.best_power_3240s_watts,
            # 3360: self.best_power_3360s_watts,
            # 3480: self.best_power_3480s_watts,
            # 3600: self.best_power_3600s_watts,
            # 3900: self.best_power_3900s_watts,
            # 4200: self.best_power_4200s_watts,
            # 4500: self.best_power_4500s_watts,
            # 4800: self.best_power_4800s_watts,
            # 5100: self.best_power_5100s_watts,
            # 5400: self.best_power_5400s_watts,
            # 5700: self.best_power_5700s_watts,
            # 6000: self.best_power_6000s_watts,
            # 6300: self.best_power_6300s_watts,
            # 6600: self.best_power_6600s_watts,
            # 7200: self.best_power_7200s_watts,
        }

        if len(answer) < MIN_REQUIRED_COORDINATES:
            raise ValueError(
                f"Insufficient coordinates for endurance modelling. Required: {MIN_REQUIRED_COORDINATES}, Found: {len(answer)}."
                f"This is a coding error. Please ensure that the export_x_to_y_for_endurance_modelling."
                f"method returns at least {MIN_REQUIRED_COORDINATES} coordinates."
            )

        # Filter out zero values (because they amount to invalid datapoints)
        answer = {k: v for k, v in answer.items() if v != 0}

        # Sort by key (if the dictionary is not empty)
        if answer:
            answer = dict(sorted(answer.items(), key=lambda item: item[0]))

        return answer

    def export_x_to_y_for_pretty_chart_drawing(self) -> dict[int, float]:
        """
        Feel free to put anything you like in this method.
        It is intended to illustrate the composite graph of the three models.
        It is not used for anything in the production flow.
        Choose whichever datapoints make the graph look pretty.


        MIN_REQUIRED_COORDINATES is a constant that defines the minimum number of coordinates required.
        for a meaningful curve fit. If and when you retune the selected x values here, there must
        always be at least MIN_REQUIRED_COORDINATES.

        Returns:
            dict[int, float]: A dictionary mapping attribute names to (int, float) values.
        """

        answer: dict[int, float] = {
            # 1: self.best_power_1s_watts,
            # 2: self.best_power_2s_watts,
            # 3: self.best_power_3s_watts,
            # # 4: self.best_power_4s_watts,
            # 5: self.best_power_5s_watts,
            # # 6: self.best_power_6s_watts,
            # # 7: self.best_power_7s_watts,
            # # 8: self.best_power_8s_watts,
            # # 9: self.best_power_9s_watts,
            # 10: self.best_power_10s_watts,
            # # 11: self.best_power_11s_watts,
            # # 12: self.best_power_12s_watts,
            # 13: self.best_power_13s_watts,
            # 14: self.best_power_14s_watts,
            # # 15: self.best_power_15s_watts,
            # # # 16: self.best_power_16s_watts,
            # # # 17: self.best_power_17s_watts,
            # # # 18: self.best_power_18s_watts,
            # # # 19: self.best_power_19s_watts,
            # # 20: self.best_power_20s_watts,
            # # # 21: self.best_power_21s_watts,
            # # # 22: self.best_power_22s_watts,
            # # # 23: self.best_power_23s_watts,
            # # # 24: self.best_power_24s_watts,
            # # 25: self.best_power_25s_watts,
            # # # 26: self.best_power_26s_watts,
            # # # 27: self.best_power_27s_watts,
            # # # 28: self.best_power_28s_watts,
            # # # 29: self.best_power_29s_watts,
            # # 30: self.best_power_30s_watts,
            # # 35: self.best_power_35s_watts,
            # # 40: self.best_power_40s_watts,
            # # 45: self.best_power_45s_watts,
            # # 50: self.best_power_50s_watts,
            # # 55: self.best_power_55s_watts,
            # # 60: self.best_power_60s_watts,
            # # 70: self.best_power_70s_watts,
            # # 80: self.best_power_80s_watts,
            # # 90: self.best_power_90s_watts,
            # # 100: self.best_power_100s_watts,
            # # 110: self.best_power_110s_watts,
            # # 120: self.best_power_120s_watts,
            # # 150: self.best_power_150s_watts,
            # # 180: self.best_power_180s_watts,
            # # 210: self.best_power_210s_watts,
            # # 240: self.best_power_240s_watts,
            # # 270: self.best_power_270s_watts,
            # 300: self.best_power_300s_watts,
            330: self.best_power_330s_watts,
            # 360: self.best_power_360s_watts,
            390: self.best_power_390s_watts,
            # 420: self.best_power_420s_watts,
            450: self.best_power_450s_watts,
            # 480: self.best_power_480s_watts,
            510: self.best_power_510s_watts,
            # 540: self.best_power_540s_watts,
            570: self.best_power_570s_watts,
            # # 600: self.best_power_600s_watts,
            # # 660: self.best_power_660s_watts,
            # # 720: self.best_power_720s_watts,
            # # 780: self.best_power_780s_watts,
            # # 840: self.best_power_840s_watts,
            # # 900: self.best_power_900s_watts,
            # # 960: self.best_power_960s_watts,
            # # 1020: self.best_power_1020s_watts,
            # # 1080: self.best_power_1080s_watts,
            # # 1140: self.best_power_1140s_watts,
            # # 1200: self.best_power_1200s_watts,
            # # 1320: self.best_power_1320s_watts,
            # # 1440: self.best_power_1440s_watts,
            # # 1560: self.best_power_1560s_watts,
            # # 1680: self.best_power_1680s_watts,
            # # 1800: self.best_power_1800s_watts,
            # # 1920: self.best_power_1920s_watts,
            # # 2040: self.best_power_2040s_watts,
            # # 2160: self.best_power_2160s_watts,
            # # 2280: self.best_power_2280s_watts,
            # # 2400: self.best_power_2400s_watts,
            # # # 2520: self.best_power_2520s_watts,
            # # # 2640: self.best_power_2640s_watts,
            # # # 2760: self.best_power_2760s_watts,
            # # # 2880: self.best_power_2880s_watts,
            # # # 3000: self.best_power_3000s_watts,
            # # # 3120: self.best_power_3120s_watts,
            # # # 3240: self.best_power_3240s_watts,
            # # # 3360: self.best_power_3360s_watts,
            # # # 3480: self.best_power_3480s_watts,
            # # # 3600: self.best_power_3600s_watts,
            # # # 3900: self.best_power_3900s_watts,
            # # # 4200: self.best_power_4200s_watts,
            # # # 4500: self.best_power_4500s_watts,
            # # # 4800: self.best_power_4800s_watts,
            # # # 5100: self.best_power_5100s_watts,
            # # # 5400: self.best_power_5400s_watts,
            # # # 5700: self.best_power_5700s_watts,
            # # # 6000: self.best_power_6000s_watts,
            # # # 6300: self.best_power_6300s_watts,
            # # # 6600: self.best_power_6600s_watts,
            # # # 7200: self.best_power_7200s_watts,
        }

        # if len(answer) < MIN_REQUIRED_COORDINATES:

        # Filter out zero values (because they amount to invalid datapoints)
        answer = {k: v for k, v in answer.items() if v != 0}

        # Sort by key (if the dictionary is not empty)
        if answer:
            answer = dict(sorted(answer.items(), key=lambda item: item[0]))

        return answer

    def import_x_to_y(self, input_data: dict[int, float]) -> None:
        """
        Update the attributes of the instance based on the input_data dictionary.
        For each key in input_data, if the key corresponds to an attribute in self,
        update the attribute's value with the value from input_data.

        Args:
            input_data (dict[int, float]): A dictionary where keys are durations (in seconds)
            and values are the corresponding critical power values.
        """
        mapping: dict[int, str] = {
            1: "best_power_1s_watts",
            2: "best_power_2s_watts",
            3: "best_power_3s_watts",
            4: "best_power_4s_watts",
            5: "best_power_5s_watts",
            6: "best_power_6s_watts",
            7: "best_power_7s_watts",
            8: "best_power_8s_watts",
            9: "best_power_9s_watts",
            10: "best_power_10s_watts",
            11: "best_power_11s_watts",
            12: "best_power_12s_watts",
            13: "best_power_13s_watts",
            14: "best_power_14s_watts",
            15: "best_power_15s_watts",
            16: "best_power_16s_watts",
            17: "best_power_17s_watts",
            18: "best_power_18s_watts",
            19: "best_power_19s_watts",
            20: "best_power_20s_watts",
            21: "best_power_21s_watts",
            22: "best_power_22s_watts",
            23: "best_power_23s_watts",
            24: "best_power_24s_watts",
            25: "best_power_25s_watts",
            26: "best_power_26s_watts",
            27: "best_power_27s_watts",
            28: "best_power_28s_watts",
            29: "best_power_29s_watts",
            30: "best_power_30s_watts",
            35: "best_power_35s_watts",
            40: "best_power_40s_watts",
            45: "best_power_45s_watts",
            50: "best_power_50s_watts",
            55: "best_power_55s_watts",
            60: "best_power_60s_watts",
            70: "best_power_70s_watts",
            80: "best_power_80s_watts",
            90: "best_power_90s_watts",
            100: "best_power_100s_watts",
            110: "best_power_110s_watts",
            120: "best_power_120s_watts",
            150: "best_power_150s_watts",
            180: "best_power_180s_watts",
            210: "best_power_210s_watts",
            240: "best_power_240s_watts",
            270: "best_power_270s_watts",
            300: "best_power_300s_watts",
            330: "best_power_330s_watts",
            360: "best_power_360s_watts",
            390: "best_power_390s_watts",
            420: "best_power_420s_watts",
            450: "best_power_450s_watts",
            480: "best_power_480s_watts",
            510: "best_power_510s_watts",
            540: "best_power_540s_watts",
            570: "best_power_570s_watts",
            600: "best_power_600s_watts",
            660: "best_power_660s_watts",
            720: "best_power_720s_watts",
            780: "best_power_780s_watts",
            840: "best_power_840s_watts",
            900: "best_power_900s_watts",
            960: "best_power_960s_watts",
            1020: "best_power_1020s_watts",
            1080: "best_power_1080s_watts",
            1140: "best_power_1140s_watts",
            1200: "best_power_1200s_watts",
            1320: "best_power_1320s_watts",
            1440: "best_power_1440s_watts",
            1560: "best_power_1560s_watts",
            1680: "best_power_1680s_watts",
            1800: "best_power_1800s_watts",
            1920: "best_power_1920s_watts",
            2040: "best_power_2040s_watts",
            2160: "best_power_2160s_watts",
            2280: "best_power_2280s_watts",
            2400: "best_power_2400s_watts",
            2520: "best_power_2520s_watts",
            2640: "best_power_2640s_watts",
            2760: "best_power_2760s_watts",
            2880: "best_power_2880s_watts",
            3000: "best_power_3000s_watts",
            3120: "best_power_3120s_watts",
            3240: "best_power_3240s_watts",
            3360: "best_power_3360s_watts",
            3480: "best_power_3480s_watts",
            3600: "best_power_3600s_watts",
            3900: "best_power_3900s_watts",
            4200: "best_power_4200s_watts",
            4500: "best_power_4500s_watts",
            4800: "best_power_4800s_watts",
            5100: "best_power_5100s_watts",
            5400: "best_power_5400s_watts",
            5700: "best_power_5700s_watts",
            6000: "best_power_6000s_watts",
            6300: "best_power_6300s_watts",
            6600: "best_power_6600s_watts",
            7200: "best_power_7200s_watts",
        }

        for key, value in input_data.items():
            if key in mapping:
                setattr(self, mapping[key], value)

    @staticmethod
    def to_data_transfer_object(item: "ZwiftPower90DayBestWattsItem") -> ZwiftPower90DayBestWattsDTO:
        # fmt: off
        return ZwiftPower90DayBestWattsDTO(
            zwift_id               = item.zwift_id,
            best_power_1s_watts    = item.best_power_1s_watts,
            best_power_2s_watts    = item.best_power_2s_watts,
            best_power_3s_watts    = item.best_power_3s_watts,
            best_power_4s_watts    = item.best_power_4s_watts,
            best_power_5s_watts    = item.best_power_5s_watts,
            best_power_6s_watts    = item.best_power_6s_watts,
            best_power_7s_watts    = item.best_power_7s_watts,
            best_power_8s_watts    = item.best_power_8s_watts,
            best_power_9s_watts    = item.best_power_9s_watts,
            best_power_10s_watts   = item.best_power_10s_watts,
            best_power_11s_watts   = item.best_power_11s_watts,
            best_power_12s_watts   = item.best_power_12s_watts,
            best_power_13s_watts   = item.best_power_13s_watts,
            best_power_14s_watts   = item.best_power_14s_watts,
            best_power_15s_watts   = item.best_power_15s_watts,
            best_power_16s_watts   = item.best_power_16s_watts,
            best_power_17s_watts   = item.best_power_17s_watts,
            best_power_18s_watts   = item.best_power_18s_watts,
            best_power_19s_watts   = item.best_power_19s_watts,
            best_power_20s_watts   = item.best_power_20s_watts,
            best_power_21s_watts   = item.best_power_21s_watts,
            best_power_22s_watts   = item.best_power_22s_watts,
            best_power_23s_watts   = item.best_power_23s_watts,
            best_power_24s_watts   = item.best_power_24s_watts,
            best_power_25s_watts   = item.best_power_25s_watts,
            best_power_26s_watts   = item.best_power_26s_watts,
            best_power_27s_watts   = item.best_power_27s_watts,
            best_power_28s_watts   = item.best_power_28s_watts,
            best_power_29s_watts   = item.best_power_29s_watts,
            best_power_30s_watts   = item.best_power_30s_watts,
            best_power_35s_watts   = item.best_power_35s_watts,
            best_power_40s_watts   = item.best_power_40s_watts,
            best_power_45s_watts   = item.best_power_45s_watts,
            best_power_50s_watts   = item.best_power_50s_watts,
            best_power_55s_watts   = item.best_power_55s_watts,
            best_power_60s_watts   = item.best_power_60s_watts,
            best_power_70s_watts   = item.best_power_70s_watts,
            best_power_80s_watts   = item.best_power_80s_watts,
            best_power_90s_watts   = item.best_power_90s_watts,
            best_power_100s_watts  = item.best_power_100s_watts,
            best_power_110s_watts  = item.best_power_110s_watts,
            best_power_120s_watts  = item.best_power_120s_watts,
            best_power_150s_watts  = item.best_power_150s_watts,
            best_power_180s_watts  = item.best_power_180s_watts,
            best_power_210s_watts  = item.best_power_210s_watts,
            best_power_240s_watts  = item.best_power_240s_watts,
            best_power_270s_watts  = item.best_power_270s_watts,
            best_power_300s_watts  = item.best_power_300s_watts,
            best_power_330s_watts  = item.best_power_330s_watts,
            best_power_360s_watts  = item.best_power_360s_watts,
            best_power_390s_watts  = item.best_power_390s_watts,
            best_power_420s_watts  = item.best_power_420s_watts,
            best_power_450s_watts  = item.best_power_450s_watts,
            best_power_480s_watts  = item.best_power_480s_watts,
            best_power_510s_watts  = item.best_power_510s_watts,
            best_power_540s_watts  = item.best_power_540s_watts,
            best_power_570s_watts  = item.best_power_570s_watts,
            best_power_600s_watts  = item.best_power_600s_watts,
            best_power_660s_watts  = item.best_power_660s_watts,
            best_power_720s_watts  = item.best_power_720s_watts,
            best_power_780s_watts  = item.best_power_780s_watts,
            best_power_840s_watts  = item.best_power_840s_watts,
            best_power_900s_watts  = item.best_power_900s_watts,
            best_power_960s_watts  = item.best_power_960s_watts,
            best_power_1020s_watts = item.best_power_1020s_watts,
            best_power_1080s_watts = item.best_power_1080s_watts,
            best_power_1140s_watts = item.best_power_1140s_watts,
            best_power_1200s_watts = item.best_power_1200s_watts,
            best_power_1320s_watts = item.best_power_1320s_watts,
            best_power_1440s_watts = item.best_power_1440s_watts,
            best_power_1560s_watts = item.best_power_1560s_watts,
            best_power_1680s_watts = item.best_power_1680s_watts,
            best_power_1800s_watts = item.best_power_1800s_watts,
            best_power_1920s_watts = item.best_power_1920s_watts,
            best_power_2040s_watts = item.best_power_2040s_watts,
            best_power_2160s_watts = item.best_power_2160s_watts,
            best_power_2280s_watts = item.best_power_2280s_watts,
            best_power_2400s_watts = item.best_power_2400s_watts,
            best_power_2520s_watts = item.best_power_2520s_watts,
            best_power_2640s_watts = item.best_power_2640s_watts,
            best_power_2760s_watts = item.best_power_2760s_watts,
            best_power_2880s_watts = item.best_power_2880s_watts,
            best_power_3000s_watts = item.best_power_3000s_watts,
            best_power_3120s_watts = item.best_power_3120s_watts,
            best_power_3240s_watts = item.best_power_3240s_watts,
            best_power_3360s_watts = item.best_power_3360s_watts,
            best_power_3480s_watts = item.best_power_3480s_watts,
            best_power_3600s_watts = item.best_power_3600s_watts,
            best_power_3900s_watts = item.best_power_3900s_watts,
            best_power_4200s_watts = item.best_power_4200s_watts,
            best_power_4500s_watts = item.best_power_4500s_watts,
            best_power_4800s_watts = item.best_power_4800s_watts,
            best_power_5100s_watts = item.best_power_5100s_watts,
            best_power_5400s_watts = item.best_power_5400s_watts,
            best_power_5700s_watts = item.best_power_5700s_watts,
            best_power_6000s_watts = item.best_power_6000s_watts,
            best_power_6300s_watts = item.best_power_6300s_watts,
            best_power_6600s_watts = item.best_power_6600s_watts,
            best_power_7200s_watts = item.best_power_7200s_watts,
        )
        # fmt: on

    @staticmethod
    def to_data_transfer_objects(
        items: Sequence["ZwiftPower90DayBestWattsItem | None"] | None,
    ) -> list[ZwiftPower90DayBestWattsDTO]:
        if items is None:
            return []
        return [ZwiftPower90DayBestWattsItem.to_data_transfer_object(item) for item in items if item is not None]

    @staticmethod
    def from_data_transfer_object(
        dto: ZwiftPower90DayBestWattsDTO | None,
    ) -> "ZwiftPower90DayBestWattsItem":
        if dto is None:
            return ZwiftPower90DayBestWattsItem()
        # fmt: off
        return ZwiftPower90DayBestWattsItem(
            zwift_id               = dto.zwift_id or "",
            best_power_1s_watts    = dto.best_power_1s_watts or 0.0,
            best_power_2s_watts    = dto.best_power_2s_watts or 0.0,
            best_power_3s_watts    = dto.best_power_3s_watts or 0.0,
            best_power_4s_watts    = dto.best_power_4s_watts or 0.0,
            best_power_5s_watts    = dto.best_power_5s_watts or 0.0,
            best_power_6s_watts    = dto.best_power_6s_watts or 0.0,
            best_power_7s_watts    = dto.best_power_7s_watts or 0.0,
            best_power_8s_watts    = dto.best_power_8s_watts or 0.0,
            best_power_9s_watts    = dto.best_power_9s_watts or 0.0,
            best_power_10s_watts   = dto.best_power_10s_watts or 0.0,
            best_power_11s_watts   = dto.best_power_11s_watts or 0.0,
            best_power_12s_watts   = dto.best_power_12s_watts or 0.0,
            best_power_13s_watts   = dto.best_power_13s_watts or 0.0,
            best_power_14s_watts   = dto.best_power_14s_watts or 0.0,
            best_power_15s_watts   = dto.best_power_15s_watts or 0.0,
            best_power_16s_watts   = dto.best_power_16s_watts or 0.0,
            best_power_17s_watts   = dto.best_power_17s_watts or 0.0,
            best_power_18s_watts   = dto.best_power_18s_watts or 0.0,
            best_power_19s_watts   = dto.best_power_19s_watts or 0.0,
            best_power_20s_watts   = dto.best_power_20s_watts or 0.0,
            best_power_21s_watts   = dto.best_power_21s_watts or 0.0,
            best_power_22s_watts   = dto.best_power_22s_watts or 0.0,
            best_power_23s_watts   = dto.best_power_23s_watts or 0.0,
            best_power_24s_watts   = dto.best_power_24s_watts or 0.0,
            best_power_25s_watts   = dto.best_power_25s_watts or 0.0,
            best_power_26s_watts   = dto.best_power_26s_watts or 0.0,
            best_power_27s_watts   = dto.best_power_27s_watts or 0.0,
            best_power_28s_watts   = dto.best_power_28s_watts or 0.0,
            best_power_29s_watts   = dto.best_power_29s_watts or 0.0,
            best_power_30s_watts   = dto.best_power_30s_watts or 0.0,
            best_power_35s_watts   = dto.best_power_35s_watts or 0.0,
            best_power_40s_watts   = dto.best_power_40s_watts or 0.0,
            best_power_45s_watts   = dto.best_power_45s_watts or 0.0,
            best_power_50s_watts   = dto.best_power_50s_watts or 0.0,
            best_power_55s_watts   = dto.best_power_55s_watts or 0.0,
            best_power_60s_watts   = dto.best_power_60s_watts or 0.0,
            best_power_70s_watts   = dto.best_power_70s_watts or 0.0,
            best_power_80s_watts   = dto.best_power_80s_watts or 0.0,
            best_power_90s_watts   = dto.best_power_90s_watts or 0.0,
            best_power_100s_watts  = dto.best_power_100s_watts or 0.0,
            best_power_110s_watts  = dto.best_power_110s_watts or 0.0,
            best_power_120s_watts  = dto.best_power_120s_watts or 0.0,
            best_power_150s_watts  = dto.best_power_150s_watts or 0.0,
            best_power_180s_watts  = dto.best_power_180s_watts or 0.0,
            best_power_210s_watts  = dto.best_power_210s_watts or 0.0,
            best_power_240s_watts  = dto.best_power_240s_watts or 0.0,
            best_power_270s_watts  = dto.best_power_270s_watts or 0.0,
            best_power_300s_watts  = dto.best_power_300s_watts or 0.0,
            best_power_330s_watts  = dto.best_power_330s_watts or 0.0,
            best_power_360s_watts  = dto.best_power_360s_watts or 0.0,
            best_power_390s_watts  = dto.best_power_390s_watts or 0.0,
            best_power_420s_watts  = dto.best_power_420s_watts or 0.0,
            best_power_450s_watts  = dto.best_power_450s_watts or 0.0,
            best_power_480s_watts  = dto.best_power_480s_watts or 0.0,
            best_power_510s_watts  = dto.best_power_510s_watts or 0.0,
            best_power_540s_watts  = dto.best_power_540s_watts or 0.0,
            best_power_570s_watts  = dto.best_power_570s_watts or 0.0,
            best_power_600s_watts  = dto.best_power_600s_watts or 0.0,
            best_power_660s_watts  = dto.best_power_660s_watts or 0.0,
            best_power_720s_watts  = dto.best_power_720s_watts or 0.0,
            best_power_780s_watts  = dto.best_power_780s_watts or 0.0,
            best_power_840s_watts  = dto.best_power_840s_watts or 0.0,
            best_power_900s_watts  = dto.best_power_900s_watts or 0.0,
            best_power_960s_watts  = dto.best_power_960s_watts or 0.0,
            best_power_1020s_watts = dto.best_power_1020s_watts or 0.0,
            best_power_1080s_watts = dto.best_power_1080s_watts or 0.0,
            best_power_1140s_watts = dto.best_power_1140s_watts or 0.0,
            best_power_1200s_watts = dto.best_power_1200s_watts or 0.0,
            best_power_1320s_watts = dto.best_power_1320s_watts or 0.0,
            best_power_1440s_watts = dto.best_power_1440s_watts or 0.0,
            best_power_1560s_watts = dto.best_power_1560s_watts or 0.0,
            best_power_1680s_watts = dto.best_power_1680s_watts or 0.0,
            best_power_1800s_watts = dto.best_power_1800s_watts or 0.0,
            best_power_1920s_watts = dto.best_power_1920s_watts or 0.0,
            best_power_2040s_watts = dto.best_power_2040s_watts or 0.0,
            best_power_2160s_watts = dto.best_power_2160s_watts or 0.0,
            best_power_2280s_watts = dto.best_power_2280s_watts or 0.0,
            best_power_2400s_watts = dto.best_power_2400s_watts or 0.0,
            best_power_2520s_watts = dto.best_power_2520s_watts or 0.0,
            best_power_2640s_watts = dto.best_power_2640s_watts or 0.0,
            best_power_2760s_watts = dto.best_power_2760s_watts or 0.0,
            best_power_2880s_watts = dto.best_power_2880s_watts or 0.0,
            best_power_3000s_watts = dto.best_power_3000s_watts or 0.0,
            best_power_3120s_watts = dto.best_power_3120s_watts or 0.0,
            best_power_3240s_watts = dto.best_power_3240s_watts or 0.0,
            best_power_3360s_watts = dto.best_power_3360s_watts or 0.0,
            best_power_3480s_watts = dto.best_power_3480s_watts or 0.0,
            best_power_3600s_watts = dto.best_power_3600s_watts or 0.0,
            best_power_3900s_watts = dto.best_power_3900s_watts or 0.0,
            best_power_4200s_watts = dto.best_power_4200s_watts or 0.0,
            best_power_4500s_watts = dto.best_power_4500s_watts or 0.0,
            best_power_4800s_watts = dto.best_power_4800s_watts or 0.0,
            best_power_5100s_watts = dto.best_power_5100s_watts or 0.0,
            best_power_5400s_watts = dto.best_power_5400s_watts or 0.0,
            best_power_5700s_watts = dto.best_power_5700s_watts or 0.0,
            best_power_6000s_watts = dto.best_power_6000s_watts or 0.0,
            best_power_6300s_watts = dto.best_power_6300s_watts or 0.0,
            best_power_6600s_watts = dto.best_power_6600s_watts or 0.0,
            best_power_7200s_watts = dto.best_power_7200s_watts or 0.0,
        )
        # fmt: on

    @staticmethod
    def from_data_transfer_objects(
        dtos: Sequence[ZwiftPower90DayBestWattsDTO | None] | None,
    ) -> list["ZwiftPower90DayBestWattsItem"]:
        if dtos is None:
            return []
        return [ZwiftPower90DayBestWattsItem.from_data_transfer_object(dto) for dto in dtos if dto is not None]

    @staticmethod
    def from_zwiftpower_graph_watts_dto(dto: ZwiftPowerGraphWattsDTO | None) -> "ZwiftPower90DayBestWattsItem":
        if dto is None:
            return ZwiftPower90DayBestWattsItem()

        selected_window_effort_dtos = (
            dto.efforts_by_window_key.get(SELECTED_ZWIFTPOWER_GRAPH_WINDOW_KEY, []) if dto.efforts_by_window_key else []
        )

        effort_items = EffortItem.from_data_transfer_objects(selected_window_effort_dtos)

        best_power_x_to_y = {
            effort.x_seconds: float(effort.y_watts) for effort in effort_items if effort.x_seconds and effort.y_watts
        }

        flattened = ZwiftPower90DayBestWattsItem()

        # flattened.zwift_id = dto.zwift_id if dto.zwift_id else "" #N.B. no such data exists in the DTO. we get it later from the file name

        flattened.import_x_to_y(best_power_x_to_y)

        return flattened
