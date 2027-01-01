from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy
from dataclasses import dataclass, field
from pathlib import Path

from bundle_of_fitted_curves_item import BundleOfFittedCurvesItem
from chainable_dictionary import ChainableDictionary
from chainable_list import ChainableList
from power_curve_fitting import compute_bundle_of_fitted_curves
from rider_aliases_item import RiderAliasesItem
from rider_compute_item import RiderComputeItem, build_rider_compute_item
from rider_data_file_reading_and_writing import (
    read_team_member_list_from_json,
)
from rider_stats_builder import build_rider_stats_item
from rider_stats_item import RiderStatsItem
from route_item import RouteItem
from route_segment_item import RouteSegmentItem
from team_member_item import TeamMemberItem
from zwift_rider_profile_item import ZwiftRiderProfileItem
from zwiftid_named_file_reader import (
    read_zwiftdto_files_to_item_dict_sync,
    read_zwiftpower_90_day_best_watts_dto_files_to_item_dict_sync,
    read_zwiftracingappdto_files_to_item_dict_sync,
)
from zwiftpower_90_day_best_watts_item import ZwiftPower90DayBestWattsItem
from zwiftracingapp_item import ZwiftRacingAppItem


@dataclass
class RepositoryOfRiders:
    _zwift_items_by_zwift_id: dict[str, ZwiftRiderProfileItem] = field(default_factory=dict)
    _zwift_racing_app_items_by_zwift_id: dict[str, ZwiftRacingAppItem] = field(default_factory=dict)
    _zwiftpower_90_day_best_watts_items_by_zwift_id: dict[str, ZwiftPower90DayBestWattsItem] = field(
        default_factory=dict
    )

    _eligible_zwift_ids: list[str] = field(default_factory=list)
    _bundle_of_fitted_curves_items_by_zwift_id: dict[str, BundleOfFittedCurvesItem] = field(default_factory=dict)
    _rider_compute_items_by_zwift_id: dict[str, RiderComputeItem] = field(default_factory=dict)
    _rider_stats_items_by_zwift_id: dict[str, RiderStatsItem] = field(default_factory=dict)
    _rider_aliases_items_by_zwift_id: dict[str, RiderAliasesItem] = field(default_factory=dict)
    _team_member_items_by_zwift_id: dict[str, TeamMemberItem] = field(default_factory=dict)

    _single_segment: RouteSegmentItem = field(default_factory=RouteSegmentItem)

    _route_item: RouteItem | None = field(default_factory=RouteItem)

    def populate_repository(
        self,
        file_names: list[str] | None,  # filenames are zwift_ids. some of the files might or might not exist
        zwift_dir_path: str,
        zwiftracingapp_dir_path: str,
        zwiftpower_90_day_graph_watts_dir_path: str,
        team_member_list_dir_path: str,
        team_member_filename: str,
        route_item: RouteItem | None = None,
    ) -> bool:
        """
        Loads rider data from all four data sources, performs curve fitting, and computes rider
        statistics. This is the single entry point for populating the repository and must be called
        before any getter methods are used.

        This method is synchronous/blocking and can typically take up to a minute to complete.
        It executes the following steps in strict order:
            1. Reads Zwift profile files, ZwiftPower 90-day best power files, ZwiftRacingApp profile files
               and the team member list from disk (in parallel).
            2. Fits sprint, CP/W-prime and endurance curves to the ZwiftPower 90-day best power data.
            3. Computes RiderComputeItems for riders who have curve fit data.
            4. Builds the dict of TeamMemberItems.
            5. Computes RiderStatsItems for all riders with a Zwift profile.
            6. Computes RiderAliasesItems for all riders with a Zwift profile.

        File presence is best-effort: file_names defines the candidate set of Zwift IDs to attempt.
        Individual files may be missing on disk without causing a failure -- missing data sources
        result in default empty values being used for the affected rider.

        Args:
            file_names (list[str] | None):
                Candidate list of Zwift IDs to process. Each entry is expected to match both a
                filename on disk and a Zwift ID. If None, all files found in the directories are read.
            zwift_dir_path (str):
                Directory path containing Zwift profile files.
            zwiftracingapp_dir_path (str):
                Directory path containing ZwiftRacingApp profile files.
            zwiftpower_90_day_graph_watts_dir_path (str):
                Directory path containing ZwiftPower 90-day best-power graph files.
            team_member_list_dir_path (str):
                Directory path containing the team member list file.
            team_member_filename (str):
                Filename of the team member list JSON file.
            route_item (RouteItem | None):
                Route used to populate the route statistics of each RiderStatsItem. None means no route statistics.

        Returns:
            bool: True if the repository was populated successfully.
        """

        self._route_item = route_item

        print("Repository to read raw data is populating itself. This will take up to a minute.")
        print("\n1. Reading Zwift, ZwiftPower 90-day, ZwiftRacingApp and team member files in parallel.")

        def _read_zwift() -> dict[str, ZwiftRiderProfileItem]:
            return read_zwiftdto_files_to_item_dict_sync(Path(zwift_dir_path), file_names)

        def _read_zwiftpower() -> dict[str, ZwiftPower90DayBestWattsItem]:
            return read_zwiftpower_90_day_best_watts_dto_files_to_item_dict_sync(
                Path(zwiftpower_90_day_graph_watts_dir_path), file_names
            )

        def _read_zwiftracingapp() -> dict[str, ZwiftRacingAppItem]:
            return read_zwiftracingappdto_files_to_item_dict_sync(Path(zwiftracingapp_dir_path), file_names)

        def _read_team_members() -> dict[str, TeamMemberItem]:
            return self._make_team_member_items_by_zwift_id(Path(team_member_list_dir_path), team_member_filename)

        with ThreadPoolExecutor(max_workers=3) as executor:
            future_zwift = executor.submit(_read_zwift)
            future_zwiftpower = executor.submit(_read_zwiftpower)
            future_racingapp = executor.submit(_read_zwiftracingapp)
            future_team_members = executor.submit(_read_team_members)
            self._zwift_items_by_zwift_id = future_zwift.result()
            self._zwiftpower_90_day_best_watts_items_by_zwift_id = future_zwiftpower.result()
            self._zwift_racing_app_items_by_zwift_id = future_racingapp.result()
            self._team_member_items_by_zwift_id = future_team_members.result()

        print("\n2. Fitting sprint, cp_w', and endurance curves to ZwiftPower 90-day-best data.")

        # now that we have read all the files that we could find, we need to determine the unique set of the union of zwift_ids (dict keys) across all three datasets
        all_zwift_ids_as_set = set(self._zwift_items_by_zwift_id.keys()).union(
            self._zwiftpower_90_day_best_watts_items_by_zwift_id.keys(), self._zwift_racing_app_items_by_zwift_id.keys()
        )
        all_zwift_ids = ChainableList(all_zwift_ids_as_set).order_by(lambda zwift_id: zwift_id)

        self._bundle_of_fitted_curves_items_by_zwift_id = self._make_bundle_of_fitted_curves_items_by_zwift_id(
            all_zwift_ids
        )  # do first
        print("\n3. Building RiderComputeItems.")
        self._rider_compute_items_by_zwift_id = self._make_rider_compute_items_by_zwift_id(all_zwift_ids)  # do second
        print("\n4. Making dict of team_members.")
        self._team_member_items_by_zwift_id = self._make_team_member_items_by_zwift_id(
            Path(team_member_list_dir_path), team_member_filename
        )  # do third
        print("\n5. Building RiderStatsItems.")
        self._rider_stats_items_by_zwift_id = self._make_rider_stats_items_by_zwift_id(all_zwift_ids)  # do fourth
        print("\n6. Building RiderAliasesItems.")
        self._rider_aliases_items_by_zwift_id = self._make_rider_aliases_items_by_zwift_id(all_zwift_ids)  # do fifth
        print("\nRepository successfully populated.")

        return True

    def _make_bundle_of_fitted_curves_items_by_zwift_id(
        self, zwift_ids: list[str] | None
    ) -> dict[str, BundleOfFittedCurvesItem]:
        answer: dict[str, BundleOfFittedCurvesItem] = {}
        riders_skipped_completely: list[str] = []
        riders_with_inadequate_sprint_curve: list[str] = []
        riders_with_inadequate_cp_w_prime_curve: list[str] = []
        riders_with_inadequate_endurance_curve: list[str] = []
        riders_with_all_curves_adequate: list[str] = []
        if zwift_ids is None:
            zwift_ids = []
        print(f"    {len(zwift_ids)} candidates being curve-fitted.")
        zwiftpower_90_day_best_watts_items_by_zwift_id = self._select_by_ids(
            self._zwiftpower_90_day_best_watts_items_by_zwift_id, zwift_ids
        )
        for zwift_id, item in zwiftpower_90_day_best_watts_items_by_zwift_id.items():
            item.zwift_id = zwift_id
            bundle = compute_bundle_of_fitted_curves(zwift_id, item)
            if bundle is None:
                riders_skipped_completely.append(zwift_id)
                continue
            if bundle.fitted_sprint_curve.is_recommended is False:
                riders_with_inadequate_sprint_curve.append(zwift_id)
            if bundle.fitted_cp_w_prime_curve.is_recommended is False:
                riders_with_inadequate_cp_w_prime_curve.append(zwift_id)
            if bundle.fitted_endurance_curve.is_recommended is False:
                riders_with_inadequate_endurance_curve.append(zwift_id)
            if (
                bundle.fitted_sprint_curve.is_recommended is not False
                and bundle.fitted_cp_w_prime_curve.is_recommended is not False
                and bundle.fitted_endurance_curve.is_recommended is not False
            ):
                riders_with_all_curves_adequate.append(zwift_id)
            answer[zwift_id] = bundle

        print(
            f"    {len(zwiftpower_90_day_best_watts_items_by_zwift_id)} riders processed. {len(answer)} riders with curve fits."
        )
        print(f"    {len(riders_skipped_completely)} riders skipped due to insufficient data for curve fitting.")
        print(f"    {len(riders_with_inadequate_sprint_curve)} riders had questionable sprint curves.")
        print(f"    {len(riders_with_inadequate_cp_w_prime_curve)} riders had questionable CP/ W' curves.")
        print(f"    {len(riders_with_inadequate_endurance_curve)} riders had questionable endurance curves.")
        print(f"    {len(riders_with_all_curves_adequate)} riders had adequate sprint, CP/ W' and endurance curves.")

        return answer

    def _make_rider_compute_items_by_zwift_id(self, zwift_ids: list[str] | None) -> dict[str, RiderComputeItem]:
        """
        Iterates over the candidate Zwift IDs and builds a RiderComputeItem for each rider
        that has both a Zwift profile and curve fit data. Riders missing either data source
        are skipped -- by definition a RiderComputeItem only exists for curve-fitted riders.

        Construction of each item is delegated to build_rider_compute_item in rider_compute_item.py.
        ZwiftRacingApp data is passed through as-is and may be None; riders without it receive default
        empty values inside the builder.

        Args:
            zwift_ids (list[str] | None):
                Candidate list of Zwift IDs to process. If None, an empty list is used
                and no items are produced.

        Returns:
            dict[str, RiderComputeItem]: Dictionary of RiderComputeItems keyed by zwift_id.
            Only riders with both a ZwiftRiderProfileItem and a BundleOfFittedCurvesItem are included.
        """

        answer: dict[str, RiderComputeItem] = {}

        if zwift_ids is None:
            zwift_ids = []

        print(f"    computing rider brute items for {len(zwift_ids)} candidates.")

        for key in zwift_ids:
            zwift_rider_profile_item = self._zwift_items_by_zwift_id.get(key)
            if zwift_rider_profile_item is None:
                continue  # skip this rider if no Zwift data

            bundle_of_fitted_curves_item = self._bundle_of_fitted_curves_items_by_zwift_id.get(key)
            if bundle_of_fitted_curves_item is None:
                continue  # skip this rider if no curve fit data. by definition a Compute rider is someone with curve fit data

            answer[key] = build_rider_compute_item(
                zwift_rider_profile_item,
                self._zwift_racing_app_items_by_zwift_id.get(key),
                bundle_of_fitted_curves_item,
            )

        print(f"    completed computing brute items for {len(answer)} riders.")

        return answer

    def _make_team_member_items_by_zwift_id(self, dirpath: Path, filename: str) -> dict[str, TeamMemberItem]:
        return {z.zwift_id: z for z in read_team_member_list_from_json(dirpath, filename)}

    def _make_rider_stats_items_by_zwift_id(self, zwift_ids: list[str] | None) -> dict[str, RiderStatsItem]:
        """
        Iterates over the candidate Zwift IDs and builds a RiderStatsItem for each rider
        that has a Zwift profile. Riders without a Zwift profile are skipped -- it is the
        minimum required data source for a RiderStatsItem.

        ZwiftRacingApp data, RiderComputeItem data, and ZwiftPower 90-day watts data are all
        passed through as-is and may be None; riders missing any of these receive default empty values
        inside the builder. Construction of each item is delegated to build_rider_stats_item
        in rider_stats_builder.py.

        Args:
            zwift_ids (list[str] | None):
                Candidate list of Zwift IDs to process. If None, an empty list is used
                and no items are produced.

        Returns:
            dict[str, RiderStatsItem]: Dictionary of RiderStatsItems keyed by zwift_id.
            Only riders with a ZwiftRiderProfileItem are included.
        """

        answer: dict[str, RiderStatsItem] = {}

        if zwift_ids is None:
            zwift_ids = []

        print(f"    computing rider stats items for {len(zwift_ids)} riders.")

        for key in zwift_ids:
            zwift_rider_profile_item = self._zwift_items_by_zwift_id.get(key)
            if zwift_rider_profile_item is None:
                continue  # skip this key/rider if no Zwift data

            answer[key] = build_rider_stats_item(
                zwift_rider_profile_item,
                self._zwift_racing_app_items_by_zwift_id.get(key),
                self._rider_compute_items_by_zwift_id.get(key),
                self._zwiftpower_90_day_best_watts_items_by_zwift_id.get(key),
                self._team_member_items_by_zwift_id.get(key),
                self._route_item,
            )

        print(f"    completed computing rider stats items for {len(answer)} riders.")

        return answer

    def _make_rider_aliases_items_by_zwift_id(self, zwift_ids: list[str] | None) -> dict[str, RiderAliasesItem]:
        """
        Iterates over the candidate Zwift IDs and builds a RiderAliasesItem for each rider
        that has a Zwift profile, recording the name by which that rider is known in each
        data source. Must be called after the RiderComputeItems and RiderStatsItems are built.

        Names from sources the rider is missing from are left empty. ZwiftPower 90-day
        data carries no rider name, so alias_zwiftpower is always empty here.

        Args:
            zwift_ids (list[str] | None):
                Candidate list of Zwift IDs to process. If None, an empty list is used
                and no items are produced.

        Returns:
            dict[str, RiderAliasesItem]: Dictionary of RiderAliasesItems keyed by zwift_id.
            Only riders with a ZwiftRiderProfileItem are included.
        """

        answer: dict[str, RiderAliasesItem] = {}

        if zwift_ids is None:
            zwift_ids = []

        print(f"    computing rider aliases items for {len(zwift_ids)} riders.")

        for key in zwift_ids:
            zwift_rider_profile_item = self._zwift_items_by_zwift_id.get(key)
            if zwift_rider_profile_item is None:
                continue  # skip this key/rider if no Zwift data

            rider_stats_item = self._rider_stats_items_by_zwift_id.get(key)
            rider_compute_item = self._rider_compute_items_by_zwift_id.get(key)
            zwift_racing_app_item = self._zwift_racing_app_items_by_zwift_id.get(key)

            # fmt: off
            answer[key] = RiderAliasesItem(
                zwift_id                 = key,
                alias_rider_stats_item   = rider_stats_item.name if rider_stats_item is not None else "",
                alias_rider_compute_item = rider_compute_item.name if rider_compute_item is not None else "",
                zwift_country_code3      = zwift_rider_profile_item.country_code3,
                alias_zwift_first_name   = zwift_rider_profile_item.first_name,
                alias_zwift_last_name    = zwift_rider_profile_item.last_name,
                alias_zwiftracing_app    = zwift_racing_app_item.full_name if zwift_racing_app_item is not None else "",
            )
            # fmt: on

        print(f"    completed computing rider aliases items for {len(answer)} riders.")

        return answer

    @staticmethod
    def _select_by_ids[T](source: dict[str, T], zwift_ids: list[str] | None) -> ChainableDictionary[str, T]:
        """Returns a new dictionary of the entries for the given Zwift IDs, or of all entries if zwift_ids is None or empty."""
        entries = ChainableDictionary(source)
        return entries.intersect_keys(zwift_ids) if zwift_ids else entries

    def get_zwift_items_by_zwift_id(self, zwift_ids: list[str] | None) -> dict[str, ZwiftRiderProfileItem]:
        return deepcopy(self._select_by_ids(self._zwift_items_by_zwift_id, zwift_ids))

    def get_zwift_racing_app_items_by_zwift_id(self, zwift_ids: list[str] | None) -> dict[str, ZwiftRacingAppItem]:
        return deepcopy(self._select_by_ids(self._zwift_racing_app_items_by_zwift_id, zwift_ids))

    def get_zwiftpower_90_day_best_watts_items_by_zwift_id(
        self, zwift_ids: list[str] | None
    ) -> dict[str, ZwiftPower90DayBestWattsItem]:
        return deepcopy(self._select_by_ids(self._zwiftpower_90_day_best_watts_items_by_zwift_id, zwift_ids))

    def get_bundle_of_fitted_curves_items_by_zwift_id(
        self, zwift_ids: list[str] | None
    ) -> dict[str, BundleOfFittedCurvesItem]:
        return deepcopy(self._select_by_ids(self._bundle_of_fitted_curves_items_by_zwift_id, zwift_ids))

    def get_rider_compute_items_by_zwift_id(self, zwift_ids: list[str] | None) -> dict[str, RiderComputeItem]:
        return deepcopy(self._select_by_ids(self._rider_compute_items_by_zwift_id, zwift_ids))

    def get_rider_stats_items_by_zwift_id(self, zwift_ids: list[str] | None) -> dict[str, RiderStatsItem]:
        return deepcopy(self._select_by_ids(self._rider_stats_items_by_zwift_id, zwift_ids))

    def get_rider_aliases_items_by_zwift_id(self, zwift_ids: list[str] | None) -> dict[str, RiderAliasesItem]:
        return deepcopy(self._select_by_ids(self._rider_aliases_items_by_zwift_id, zwift_ids))

    def get_count_of_rider_compute_items(self) -> int:
        return len(self._rider_compute_items_by_zwift_id)
