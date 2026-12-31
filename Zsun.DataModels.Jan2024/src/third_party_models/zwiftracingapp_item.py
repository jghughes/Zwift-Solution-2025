from collections.abc import Sequence
from dataclasses import dataclass, field

from zwift_id_base import ZwiftIdBase
from zwiftracingapp_dto import MaxRatingsDTO, PowerProfileDTO, RatingWithCategoryDTO, VeloCategoryDTO, ZwiftRacingAppDTO


@dataclass
class VeloCategoryItem:
    velo_cat_name: str = ""
    velo_cat_num: int = 0

    @staticmethod
    def from_data_transfer_object(dto: VeloCategoryDTO | None) -> "VeloCategoryItem":
        if dto is None:
            return VeloCategoryItem()
        # fmt: off
        return VeloCategoryItem(
            velo_cat_name = dto.velo_cat_name or "",
            velo_cat_num  = dto.velo_cat_num or 0,
        )
        # fmt: on

    @staticmethod
    def to_data_transfer_object(item: "VeloCategoryItem | None") -> VeloCategoryDTO:
        if item is None:
            return VeloCategoryDTO()
        # fmt: off
        return VeloCategoryDTO(
            velo_cat_name = item.velo_cat_name,
            velo_cat_num  = item.velo_cat_num,
        )
        # fmt: on

    @staticmethod
    def to_data_transfer_objects(items: Sequence["VeloCategoryItem | None"] | None) -> list[VeloCategoryDTO]:
        if items is None:
            return []
        return [VeloCategoryItem.to_data_transfer_object(item) for item in items if item is not None]

    @staticmethod
    def from_data_transfer_objects(dtos: Sequence[VeloCategoryDTO | None] | None) -> list["VeloCategoryItem"]:
        if dtos is None:
            return []
        return [VeloCategoryItem.from_data_transfer_object(dto) for dto in dtos if dto is not None]


@dataclass
class RatingWithCategoryItem:
    velo_rating: float = 0.0
    velo_category: VeloCategoryItem = field(default_factory=VeloCategoryItem)

    @staticmethod
    def from_data_transfer_object(dto: RatingWithCategoryDTO | None) -> "RatingWithCategoryItem":
        if dto is None:
            return RatingWithCategoryItem()
        # fmt: off
        return RatingWithCategoryItem(
            velo_rating   = dto.velo_rating or 0.0,
            velo_category = VeloCategoryItem.from_data_transfer_object(dto.velo_category),
        )
        # fmt: on

    @staticmethod
    def to_data_transfer_object(item: "RatingWithCategoryItem | None") -> RatingWithCategoryDTO:
        if item is None:
            return RatingWithCategoryDTO()
        # fmt: off
        return RatingWithCategoryDTO(
            velo_rating   = item.velo_rating,
            velo_category = VeloCategoryItem.to_data_transfer_object(item.velo_category),
        )
        # fmt: on

    @staticmethod
    def to_data_transfer_objects(
        items: Sequence["RatingWithCategoryItem | None"] | None,
    ) -> list[RatingWithCategoryDTO]:
        if items is None:
            return []
        return [RatingWithCategoryItem.to_data_transfer_object(item) for item in items if item is not None]

    @staticmethod
    def from_data_transfer_objects(
        dtos: Sequence[RatingWithCategoryDTO | None] | None,
    ) -> list["RatingWithCategoryItem"]:
        if dtos is None:
            return []
        return [RatingWithCategoryItem.from_data_transfer_object(dto) for dto in dtos if dto is not None]


@dataclass
class MaxRatingsItem:
    max_rating_30_days: RatingWithCategoryItem = field(default_factory=RatingWithCategoryItem)
    max_rating_90_days: RatingWithCategoryItem = field(default_factory=RatingWithCategoryItem)

    @staticmethod
    def from_data_transfer_object(dto: MaxRatingsDTO | None) -> "MaxRatingsItem":
        if dto is None:
            return MaxRatingsItem()
        # fmt: off
        return MaxRatingsItem(
            max_rating_30_days = RatingWithCategoryItem.from_data_transfer_object(dto.max_rating_30_days),
            max_rating_90_days = RatingWithCategoryItem.from_data_transfer_object(dto.max_rating_90_days),
        )
        # fmt: on

    @staticmethod
    def to_data_transfer_object(item: "MaxRatingsItem | None") -> MaxRatingsDTO:
        if item is None:
            return MaxRatingsDTO()
        # fmt: off
        return MaxRatingsDTO(
            max_rating_30_days = RatingWithCategoryItem.to_data_transfer_object(item.max_rating_30_days),
            max_rating_90_days = RatingWithCategoryItem.to_data_transfer_object(item.max_rating_90_days),
        )
        # fmt: on

    @staticmethod
    def to_data_transfer_objects(items: Sequence["MaxRatingsItem | None"] | None) -> list[MaxRatingsDTO]:
        if items is None:
            return []
        return [MaxRatingsItem.to_data_transfer_object(item) for item in items if item is not None]

    @staticmethod
    def from_data_transfer_objects(dtos: Sequence[MaxRatingsDTO | None] | None) -> list["MaxRatingsItem"]:
        if dtos is None:
            return []
        return [MaxRatingsItem.from_data_transfer_object(dto) for dto in dtos if dto is not None]


@dataclass
class PowerProfileItem:
    wkg_5s: float = 0.0
    wkg_15s: float = 0.0
    wkg_30s: float = 0.0
    wkg_60s: float = 0.0
    wkg_120s: float = 0.0
    wkg_300s: float = 0.0
    wkg_1200s: float = 0.0
    w_5s: float = 0.0
    w_15s: float = 0.0
    w_30s: float = 0.0
    w_60s: float = 0.0
    w_120s: float = 0.0
    w_300s: float = 0.0
    w_1200s: float = 0.0
    w_cp: float = 0.0  # Critical Power
    kj_awc: float = 0.0  # Anaerobic Work Capacity

    @staticmethod
    def from_data_transfer_object(dto: PowerProfileDTO | None) -> "PowerProfileItem":
        if dto is None:
            return PowerProfileItem()
        # fmt: off
        return PowerProfileItem(
            wkg_5s    = dto.wkg_5s or 0.0,
            wkg_15s   = dto.wkg_15s or 0.0,
            wkg_30s   = dto.wkg_30s or 0.0,
            wkg_60s   = dto.wkg_60s or 0.0,
            wkg_120s  = dto.wkg_120s or 0.0,
            wkg_300s  = dto.wkg_300s or 0.0,
            wkg_1200s = dto.wkg_1200s or 0.0,
            w_5s      = dto.w_5s or 0.0,
            w_15s     = dto.w_15s or 0.0,
            w_30s     = dto.w_30s or 0.0,
            w_60s     = dto.w_60s or 0.0,
            w_120s    = dto.w_120s or 0.0,
            w_300s    = dto.w_300s or 0.0,
            w_1200s   = dto.w_1200s or 0.0,
            w_cp      = dto.w_cp or 0.0,
            kj_awc    = dto.kj_awc or 0.0,
        )
        # fmt: on

    @staticmethod
    def to_data_transfer_object(item: "PowerProfileItem | None") -> PowerProfileDTO:
        if item is None:
            return PowerProfileDTO()
        # fmt: off
        return PowerProfileDTO(
            wkg_5s    = item.wkg_5s,
            wkg_15s   = item.wkg_15s,
            wkg_30s   = item.wkg_30s,
            wkg_60s   = item.wkg_60s,
            wkg_120s  = item.wkg_120s,
            wkg_300s  = item.wkg_300s,
            wkg_1200s = item.wkg_1200s,
            w_5s      = item.w_5s,
            w_15s     = item.w_15s,
            w_30s     = item.w_30s,
            w_60s     = item.w_60s,
            w_120s    = item.w_120s,
            w_300s    = item.w_300s,
            w_1200s   = item.w_1200s,
            w_cp      = item.w_cp,
            kj_awc    = item.kj_awc,
        )
        # fmt: on

    @staticmethod
    def to_data_transfer_objects(items: Sequence["PowerProfileItem | None"] | None) -> list[PowerProfileDTO]:
        if items is None:
            return []
        return [PowerProfileItem.to_data_transfer_object(item) for item in items if item is not None]

    @staticmethod
    def from_data_transfer_objects(dtos: Sequence[PowerProfileDTO | None] | None) -> list["PowerProfileItem"]:
        if dtos is None:
            return []
        return [PowerProfileItem.from_data_transfer_object(dto) for dto in dtos if dto is not None]


@dataclass
class ZwiftRacingAppItem(ZwiftIdBase):
    full_name: str = ""  # Name of the rider
    gender_code: str = ""  # Gender of the rider
    country_code2: str = ""  # Country of the rider
    age_group: str = ""  # Age category of the rider
    height_cm: float = 0.0  # Height in centimeters
    weight_kg: float = 0.0  # Weight in kilograms
    zwiftpower_race_category: str = ""  # ZwiftPower category
    zwiftpower_ftp_watts: float = 0.0  # ZwiftPower FTP
    power_profile: PowerProfileItem = field(default_factory=PowerProfileItem)  # Power data
    race_max_ratings: MaxRatingsItem = field(default_factory=MaxRatingsItem)  # Race data
    velo_max_ratings: MaxRatingsItem = field(default_factory=MaxRatingsItem)  # Velo data

    @staticmethod
    def from_data_transfer_object(dto: ZwiftRacingAppDTO | None) -> "ZwiftRacingAppItem":
        if dto is None:
            return ZwiftRacingAppItem()
        # fmt: off
        return ZwiftRacingAppItem(
            zwift_id                 = dto.zwift_id or "",
            full_name                = dto.full_name or "",
            gender_code              = dto.gender_code or "",
            country_code2            = dto.country_code2 or "",
            age_group                = dto.age_group or "",
            height_cm                = dto.height_cm or 0.0,
            weight_kg                = dto.weight_kg or 0.0,
            zwiftpower_race_category = dto.zwiftpower_race_category or "",
            zwiftpower_ftp_watts     = dto.zwiftpower_ftp_watts or 0.0,
            power_profile            = PowerProfileItem.from_data_transfer_object(dto.power_profile),
            race_max_ratings         = MaxRatingsItem.from_data_transfer_object(dto.race_max_ratings),
            velo_max_ratings         = MaxRatingsItem.from_data_transfer_object(dto.velo_max_ratings),
        )
        # fmt: on

    @staticmethod
    def to_data_transfer_object(item: "ZwiftRacingAppItem | None") -> ZwiftRacingAppDTO:
        if item is None:
            return ZwiftRacingAppDTO()
        # fmt: off
        return ZwiftRacingAppDTO(
            zwift_id                 = item.zwift_id,
            full_name                = item.full_name,
            gender_code              = item.gender_code,
            country_code2            = item.country_code2,
            age_group                = item.age_group,
            height_cm                = item.height_cm,
            weight_kg                = item.weight_kg,
            zwiftpower_race_category = item.zwiftpower_race_category,
            zwiftpower_ftp_watts     = item.zwiftpower_ftp_watts,
            power_profile            = PowerProfileItem.to_data_transfer_object(item.power_profile),
            race_max_ratings         = MaxRatingsItem.to_data_transfer_object(item.race_max_ratings),
            velo_max_ratings         = MaxRatingsItem.to_data_transfer_object(item.velo_max_ratings),
        )
        # fmt: on

    @staticmethod
    def to_data_transfer_objects(items: Sequence["ZwiftRacingAppItem | None"] | None) -> list[ZwiftRacingAppDTO]:
        if items is None:
            return []
        return [ZwiftRacingAppItem.to_data_transfer_object(item) for item in items if item is not None]

    @staticmethod
    def from_data_transfer_objects(dtos: Sequence[ZwiftRacingAppDTO | None] | None) -> list["ZwiftRacingAppItem"]:
        if dtos is None:
            return []
        return [ZwiftRacingAppItem.from_data_transfer_object(dto) for dto in dtos if dto is not None]
