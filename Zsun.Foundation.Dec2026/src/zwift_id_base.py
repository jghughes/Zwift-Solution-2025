from collections.abc import Mapping
from dataclasses import dataclass
from typing import Protocol


class HasZwiftId(Protocol):
    zwift_id: str


@dataclass(eq=True)
class ZwiftIdBase(HasZwiftId):
    zwift_id: str = ""


@dataclass(eq=True, frozen=True)
class FrozenZwiftIdBase(HasZwiftId):
    zwift_id: str = ""


def lookup_items_by_zwift_id[T: HasZwiftId](
    zwift_ids: list[str], items_by_zwift_id: Mapping[str, T], item_type: type[T]
) -> list[T]:
    """
    Returns the items of concrete type T found in the mapping for each zwift_id in zwift_ids,
    in the same order as zwift_ids. An ID that appears more than once yields the same item more
    than once; duplicates are deliberately preserved (a rider may fill several paceline slots).
    IDs missing from the mapping, or mapped to an item that is not a T, are skipped with a printed message.
    """
    items: list[T] = []
    for zwift_id in zwift_ids:
        if zwift_id in items_by_zwift_id:
            item = items_by_zwift_id[zwift_id]
            if isinstance(item, item_type):
                items.append(item)
            else:
                print(f"zwift_id '{zwift_id}' found, but item is not of type {item_type.__name__}. Skipping.")
        else:
            print(f"zwift_id '{zwift_id}' not found in items_by_zwift_id. Skipping.")
    return items
