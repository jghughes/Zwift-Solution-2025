from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy
from dataclasses import dataclass, field
from pathlib import Path

from custom_file_read_write import (
    read_team_member_list_todict_from_json,
)
from jgh_dictionary import JghDictionary
from jgh_list import JghList
from jgh_power_curve_fitting import (
    do_curve_fit_with_critical_power_model,
    do_curve_fit_with_decay_model,
    do_curve_fit_with_exponential_fatigue_model,
)
from model_builders import build_CurveFittingResultItem, build_RiderComputeItem, build_RiderStatsItem
from paceline_modelling_items import CurveFittingResultItem
from rider_aliases_item import RiderAliasesItem
from rider_compute_item import RiderComputeItem
from rider_stats_item import RiderStatsItem
from route_item import RouteItem
from slope_bucket_item import SlopeBucketItem
from team_member_item import TeamMemberItem
from zwift_item import ZwiftItem
from zwiftid_named_file_reader import (
    read_zwiftdto_files_to_item_dict_sync,
    read_zwiftpower90daywattsdto_files_to_item_dict_sync,
    read_zwiftracingappdto_files_to_item_dict_sync,
)
from zwiftpower_flattened_90_day_watts_item import ZwiftPowerFlattened90dayWattsItem
from zwiftracingapp_item import ZwiftRacingAppItem


@dataclass
class RepositoryOfRiders:
    _dict_of_ZwiftItem: dict[str, ZwiftItem] = field(default_factory=dict)
    _dict_of_ZwiftRacingAppItem: dict[str, ZwiftRacingAppItem] = field(default_factory=dict)
    _dict_of_ZwiftPower90dayWattsItem: dict[str, ZwiftPowerFlattened90dayWattsItem] = field(default_factory=dict)

    _eligible_IDs: list[str] = field(default_factory=list)
    _computed_dict_of_curveFitItem: dict[str, CurveFittingResultItem] = field(default_factory=dict)
    _computed_dict_of_riderComputeItem: dict[str, RiderComputeItem] = field(default_factory=dict)
    _computed_dict_of_riderStatsItem: dict[str, RiderStatsItem] = field(default_factory=dict)
    _computed_dict_of_riderAliasesItem: dict[str, RiderAliasesItem] = field(default_factory=dict)
    _computed_dict_of_teamMemberItem: dict[str, TeamMemberItem] = field(default_factory=dict)

    _singleSegment: SlopeBucketItem = field(default_factory=SlopeBucketItem)

    _routeItem: RouteItem | None = field(default_factory=RouteItem)

    # The main method to populate the repository. This is where the heavy lifting happens: reading files, doing curve fitting, and computing rider statistics. This method is synchronous/blocking and can take up to a minute to complete. It presumes that all files are present on local hard-drive and that their names match file_names and that the filenames match the zwiftIDs of the riders. In practice some or many files might be missing....
    def populate_repository(
        self,
        file_names: list[str] | None,  # filenames are zwiftIDs. some of the files might or might not exist
        zwift_dir_path: str,
        zwiftracingapp_dir_path: str,
        zwiftpower_90day_graph_watts_dir_path: str,
        team_member_list_dir_path: str,
        team_member_filename: str,
        routeItem: RouteItem | None = None,
    ) -> bool:
        """
        Loads rider data from all three data sources, performs curve fitting, and computes rider
        statistics. This is the single entry point for populating the repository and must be called
        before any getter methods are used.

        This method is synchronous/blocking and can typically take up to a minute to complete.
        It executes the following steps in strict order:
            1. Reads Zwift profile files from disk.
            2. Reads ZwiftPower 90-day power watts files from disk.
            3. Reads ZwiftRacingApp profile files from disk.
            4. Reads the launch-date snapshot file for the accelerated levelling-up scheme.
            5. Fits decay and CP/W-prime curves to the 90-day power watts data.
            6. Computes RiderComputeItems for riders who have curve fit data.
            7. Computes RiderStatsItems for all riders with a Zwift profile.
            8. Computes RiderAliasesItems for all riders with a Zwift profile.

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
            zwiftpower_90day_graph_watts_dir_path (str):
                Directory path containing ZwiftPower 90-day best-power graph files.
            filepath_snapshot_of__RiderStatsItems_when_accelerated_levelling_up_launched (str | None):
                Full file path to the JSON snapshot of RiderStatsItems captured at the launch date
                of the accelerated levelling-up scheme. Used to compute projected_accelerated_level
                for eligible riders.

        Returns:
            bool: True if the repository was populated successfully.
        """

        self._routeItem = routeItem

        print("Repository to read raw data is populating itself. This will take up to a minute.")
        print("\n1-3. Reading Zwift, ZwiftPower 90-day, and ZwiftRacingApp files in parallel.")

        def _read_zwift() -> dict[str, ZwiftItem]:
            return read_zwiftdto_files_to_item_dict_sync(Path(zwift_dir_path), file_names)

        def _read_zwiftpower() -> dict[str, ZwiftPowerFlattened90dayWattsItem]:
            return read_zwiftpower90daywattsdto_files_to_item_dict_sync(
                Path(zwiftpower_90day_graph_watts_dir_path), file_names
            )

        def _read_zwiftracingapp() -> dict[str, ZwiftRacingAppItem]:
            return read_zwiftracingappdto_files_to_item_dict_sync(Path(zwiftracingapp_dir_path), file_names)

        def _read_team_members() -> dict[str, TeamMemberItem]:
            return read_team_member_list_todict_from_json(Path(team_member_list_dir_path), team_member_filename)

        with ThreadPoolExecutor(max_workers=3) as executor:
            future_zwift = executor.submit(_read_zwift)
            future_zwiftpower = executor.submit(_read_zwiftpower)
            future_racingapp = executor.submit(_read_zwiftracingapp)
            future_team_members = executor.submit(_read_team_members)
            self._dict_of_ZwiftItem = future_zwift.result()
            self._dict_of_ZwiftPower90dayWattsItem = future_zwiftpower.result()
            self._dict_of_ZwiftRacingAppItem = future_racingapp.result()
            self._computed_dict_of_teamMemberItem = future_team_members.result()

        print("\n5. Fitting curves to 90-day power watts datapoints.")

        # now that we have read all the files that we could find, we need to determine the unique set of the union of zwiftIDs (dict keys) across all three datasets
        all_zwift_ids_as_set = set(self._dict_of_ZwiftItem.keys()).union(
            self._dict_of_ZwiftPower90dayWattsItem.keys(), self._dict_of_ZwiftRacingAppItem.keys()
        )
        all_zwift_ids = JghList(all_zwift_ids_as_set).order_by(lambda zwift_id: zwift_id)

        self._computed_dict_of_curveFitItem = self._do_power_graph_curve_fitting(all_zwift_ids)  # do first
        print("\n6. Building RiderComputeItems.")
        self._computed_dict_of_riderComputeItem = self._make_dict_of_RiderComputeItem(all_zwift_ids)  # do second
        print("\n7. Making dict of team_members.")
        self._computed_dict_of_teamMemberItem = self._make_dict_of_TeamMemberItem(
            Path(team_member_list_dir_path), team_member_filename
        )  # do third
        print("\n8. Building RiderStatsItems.")
        self._computed_dict_of_riderStatsItem = self._make_dict_of_RiderStatsItem(all_zwift_ids)  # do fourth
        print("\n9. Building RiderAliasesItems.")
        self._computed_dict_of_riderAliasesItem = self._make_dict_of_RiderAliasesItem(all_zwift_ids)  # do fifth
        print("\nRepository successfully populated.")

        return True

    # Getters for the repository. Each returns a deep copy so that callers cannot mutate repository state.

    @staticmethod
    def _select_by_ids[T](source: dict[str, T], zwift_ids: list[str] | None) -> JghDictionary[str, T]:
        """Returns a new dictionary of the entries for the given Zwift IDs, or of all entries if zwift_ids is None or empty."""
        entries = JghDictionary(source)
        return entries.intersect_keys(zwift_ids) if zwift_ids else entries

    def get_dict_of_ZwiftItem_by_ids(self, zwift_ids: list[str] | None) -> dict[str, ZwiftItem]:
        return deepcopy(self._select_by_ids(self._dict_of_ZwiftItem, zwift_ids))

    def get_dict_of_ZwiftRacingAppItem_by_ids(self, zwift_ids: list[str] | None) -> dict[str, ZwiftRacingAppItem]:
        return deepcopy(self._select_by_ids(self._dict_of_ZwiftRacingAppItem, zwift_ids))

    def get_dict_of_ZwiftPower90dayWattsItem_by_ids(
        self, zwift_ids: list[str] | None
    ) -> dict[str, ZwiftPowerFlattened90dayWattsItem]:
        return deepcopy(self._select_by_ids(self._dict_of_ZwiftPower90dayWattsItem, zwift_ids))

    def get_dict_of_RiderComputeItem_by_ids(self, zwift_ids: list[str] | None) -> dict[str, RiderComputeItem]:
        return deepcopy(self._select_by_ids(self._computed_dict_of_riderComputeItem, zwift_ids))

    def get_dict_of_RiderStatsItem_by_ids(self, zwift_ids: list[str] | None) -> dict[str, RiderStatsItem]:
        return deepcopy(self._select_by_ids(self._computed_dict_of_riderStatsItem, zwift_ids))

    def get_dict_of_RiderAliasesItem_by_ids(self, zwift_ids: list[str] | None) -> dict[str, RiderAliasesItem]:
        return deepcopy(self._select_by_ids(self._computed_dict_of_riderAliasesItem, zwift_ids))

    def get_count_of_RiderComputeItems(self) -> int:
        return len(self._computed_dict_of_riderComputeItem)

    # ...the heavy lifting: building the repository

    def _do_power_graph_curve_fitting(self, zwift_ids: list[str] | None) -> dict[str, CurveFittingResultItem]:
        min_coordinates = 4
        skipped_count = 0
        answer: dict[str, CurveFittingResultItem] = {}

        if zwift_ids is None:
            zwift_ids = []

        print(f"Repository message: attempting curvefits for {len(zwift_ids)} candidates.")

        # by definition we only do curve fitting on those zwift_ids that have ZwiftPower90dayWattsItem data

        # operates on the live items on purpose: zwift_id is written back onto each stored item below
        dict_of_90dayWattsItem = self._select_by_ids(self._dict_of_ZwiftPower90dayWattsItem, zwift_ids)

        for zwift_id, item in dict_of_90dayWattsItem.items():
            item.zwift_id = zwift_id

            ordinates = item.export_all_x_y_ordinates()

            if not ordinates:
                # print(f"Repository message: ZwiftID={item.zwift_id} has no x_y ordinates from zwiftpower data. Skipped.")
                skipped_count += 1
                continue

            if all(value == 0 for value in ordinates.values()):
                # print(f"Repository message: ZwiftID={item.zwift_id} has empty data. Skipped.")
                skipped_count += 1
                continue

            raw_xy_data_sprint = item.export_x_y_ordinates_for_sprint_zone_modelling()
            raw_xy_data_cp_w_prime = item.export_x_y_ordinates_for_cp_w_prime_modelling()
            raw_xy_data_one_hour = item.export_x_y_ordinates_for_one_hour_zone_modelling()

            if (
                len(raw_xy_data_sprint) < 4
                or len(raw_xy_data_cp_w_prime) < min_coordinates
                or len(raw_xy_data_one_hour) < min_coordinates
            ):
                # print(f"Repository message: ZwiftID={item.zwift_id} is too sparse for reliable modelling. Skipped")
                skipped_count += 1
                continue

            try:
                coefficient_decay_curve, exponent_decay_curve, r_squared_decay_curve, _, _ = (
                    do_curve_fit_with_decay_model(raw_xy_data_one_hour)
                )
                (
                    extrapolated_instantaneous_power_watts,
                    asymptotic_power_watts,
                    fatigue_time_constant_seconds,
                    r_squared_exponential_fatigue,
                    _,
                    _,
                ) = do_curve_fit_with_exponential_fatigue_model(raw_xy_data_sprint)
                critical_power_cp_w_prime, work_capacity_cp_w_prime, r_squared_cp_w_prime, _, _ = (
                    do_curve_fit_with_critical_power_model(raw_xy_data_cp_w_prime)
                )
            except (ValueError, RuntimeError):
                # ValueError: too few non-zero points for a model. RuntimeError: scipy curve_fit did not converge.
                # print(f"Repository message: ZwiftID={item.zwift_id} curve fit failed. Skipped.")
                skipped_count += 1
                continue

            answer[zwift_id] = build_CurveFittingResultItem(
                zwift_id=zwift_id,
                extrapolated_instantaneous_power_watts_exponential_fatigue_curve=extrapolated_instantaneous_power_watts,
                asymptotic_power_watts_exponential_fatigue_curve=asymptotic_power_watts,
                fatigue_time_constant_seconds_exponential_fatigue_curve=fatigue_time_constant_seconds,
                r_squared_exponential_fatigue_best_fit=r_squared_exponential_fatigue,
                critical_power_parameter_cp_w_prime_curve=critical_power_cp_w_prime,
                work_capacity_parameter_cp_w_prime_curve=work_capacity_cp_w_prime,
                r_squared_cp_w_prime_best_fit=r_squared_cp_w_prime,
                coefficient_decay_curve=coefficient_decay_curve,
                exponent_decay_curve=exponent_decay_curve,
                r_squared_decay_curve_best_fit=r_squared_decay_curve,
            )
        print(
            f"Repository message: curve fitting completed. Total riders processed: {len(dict_of_90dayWattsItem)}. Riders skipped due to insufficient data: {skipped_count}. Riders with curve fits: {len(answer)}."
        )
        return answer

    def _make_dict_of_RiderComputeItem(self, zwift_ids: list[str] | None) -> dict[str, RiderComputeItem]:
        """
        Iterates over the candidate Zwift IDs and builds a RiderComputeItem for each rider
        that has both a Zwift profile and curve fit data. Riders missing either data source
        are skipped -- by definition a RiderComputeItem only exists for curve-fitted riders.

        Construction of each item is delegated to build_RiderComputeItem in model_builders.py.
        ZwiftRacingApp data is passed through as-is and may be None; riders without it receive default
        empty values inside the builder.

        Args:
            zwift_ids (list[str] | None):
                Candidate list of Zwift IDs to process. If None, an empty list is used
                and no items are produced.

        Returns:
            dict[str, RiderComputeItem]: Dictionary of RiderComputeItems keyed by zwift_id.
            Only riders with both a ZwiftItem and a CurveFittingResultItem are included.
        """

        answer: dict[str, RiderComputeItem] = {}

        if zwift_ids is None:
            zwift_ids = []

        print(f"Repository message: computing rider brute items for {len(zwift_ids)} candidates.")

        for key in zwift_ids:
            zwiftItem = self._dict_of_ZwiftItem.get(key)
            if zwiftItem is None:
                continue  # skip this rider if no Zwift data

            jghcurveItem = self._computed_dict_of_curveFitItem.get(key)
            if jghcurveItem is None:
                continue  # skip this rider if no curve fit data. by definition a Compute rider is someone with curve fit data

            answer[key] = build_RiderComputeItem(
                zwiftItem,
                self._dict_of_ZwiftRacingAppItem.get(key),
                jghcurveItem,
            )

        print(f"Repository message: completed computing brute items for {len(answer)} riders.")

        return answer

    def _make_dict_of_TeamMemberItem(self, dirpath: Path, filename: str) -> dict[str, TeamMemberItem]:
        return read_team_member_list_todict_from_json(dirpath, filename)

    def _make_dict_of_RiderStatsItem(self, zwift_ids: list[str] | None) -> dict[str, RiderStatsItem]:
        """
        Iterates over the candidate Zwift IDs and builds a RiderStatsItem for each rider
        that has a Zwift profile. Riders without a Zwift profile are skipped -- it is the
        minimum required data source for a RiderStatsItem.

        ZwiftRacingApp data, RiderComputeItem data, and ZwiftPower 90-day watts data are all
        passed through as-is and may be None; riders missing any of these receive default empty values
        inside the builder. Construction of each item is delegated to build_RiderStatsItem
        in model_builders.py.

        The projected_accelerated_level for each rider is resolved here before the builder
        is called, as it requires access to the launch-date snapshot dictionary which is
        repository state and not available inside the builder.

        Args:
            zwift_ids (list[str] | None):
                Candidate list of Zwift IDs to process. If None, an empty list is used
                and no items are produced.

        Returns:
            dict[str, RiderStatsItem]: Dictionary of RiderStatsItems keyed by zwift_id.
            Only riders with a ZwiftItem are included.
        """

        answer: dict[str, RiderStatsItem] = {}

        if zwift_ids is None:
            zwift_ids = []

        print(f"Repository message: computing rider stats items for {len(zwift_ids)} riders.")

        for key in zwift_ids:
            zwiftItem = self._dict_of_ZwiftItem.get(key)
            if zwiftItem is None:
                continue  # skip this key/rider if no Zwift data

            answer[key] = build_RiderStatsItem(
                zwiftItem,
                self._dict_of_ZwiftRacingAppItem.get(key),
                self._computed_dict_of_riderComputeItem.get(key),
                self._dict_of_ZwiftPower90dayWattsItem.get(key),
                self._computed_dict_of_teamMemberItem.get(key),
                self._routeItem,
            )

        print(f"Repository message: completed computing rider stats items for {len(answer)} riders.")

        return answer

    def _make_dict_of_RiderAliasesItem(self, zwift_ids: list[str] | None) -> dict[str, RiderAliasesItem]:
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
            Only riders with a ZwiftItem are included.
        """

        answer: dict[str, RiderAliasesItem] = {}

        if zwift_ids is None:
            zwift_ids = []

        print(f"Repository message: computing rider aliases items for {len(zwift_ids)} riders.")

        for key in zwift_ids:
            zwiftItem = self._dict_of_ZwiftItem.get(key)
            if zwiftItem is None:
                continue  # skip this key/rider if no Zwift data

            statsItem = self._computed_dict_of_riderStatsItem.get(key)
            computeItem = self._computed_dict_of_riderComputeItem.get(key)
            racingAppItem = self._dict_of_ZwiftRacingAppItem.get(key)

            answer[key] = RiderAliasesItem(
                zwift_id=key,
                alias_rider_stats_item=statsItem.name if statsItem is not None else "",
                alias_rider_compute_item=computeItem.name if computeItem is not None else "",
                zwift_country_code3=zwiftItem.country_code3,
                alias_zwift_first_name=zwiftItem.first_name,
                alias_zwift_last_name=zwiftItem.last_name,
                alias_zwiftracing_app=racingAppItem.full_name if racingAppItem is not None else "",
            )

        print(f"Repository message: completed computing rider aliases items for {len(answer)} riders.")

        return answer
