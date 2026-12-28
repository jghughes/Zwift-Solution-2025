from collections.abc import Sequence
from dataclasses import dataclass

from team_member_dto import TeamMemberDTO
from zwift_id_base import ZwiftIdBase


@dataclass
class TeamMemberItem(ZwiftIdBase):
    rider_name: str = ""
    team_name: str = ""

    @staticmethod
    def to_dataTransferObject(item: "TeamMemberItem | None") -> TeamMemberDTO:
        if item is None:
            return TeamMemberDTO()
        # fmt: off
        return TeamMemberDTO(
            zwift_id   = item.zwift_id,
            rider_name = item.rider_name,
            team_name  = item.team_name,
        )
        # fmt: on

    @staticmethod
    def to_dataTransferObjects(items: Sequence["TeamMemberItem | None"] | None) -> list[TeamMemberDTO]:
        if items is None:
            return []
        return [TeamMemberItem.to_dataTransferObject(item) for item in items if item is not None]

    @staticmethod
    def from_dataTransferObject(dto: "TeamMemberDTO | None") -> "TeamMemberItem":
        if dto is None:
            return TeamMemberItem()
        item = TeamMemberItem()
        # fmt: off
        item.zwift_id   = dto.zwift_id
        item.rider_name = dto.rider_name
        item.team_name  = dto.team_name
        # fmt: on
        return item

    @staticmethod
    def from_dataTransferObjects(dtos: Sequence[TeamMemberDTO | None] | None) -> list["TeamMemberItem"]:
        if dtos is None:
            return []
        return [TeamMemberItem.from_dataTransferObject(dto) for dto in dtos if dto is not None]
