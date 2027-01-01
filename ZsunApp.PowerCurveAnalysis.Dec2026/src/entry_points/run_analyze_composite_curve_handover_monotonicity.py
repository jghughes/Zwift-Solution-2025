import logging
import time

from tabulate import tabulate

from active_racer_power_data_loading import validate_dirpaths_and_filenames
from application_exceptions import AlertMessageError
from json_logging import log_event, setup_json_logging
from number_and_time_formatting import format_elapsed_seconds_for_display
from repository_of_riders import RepositoryOfRiders
from rider_compute_item import RiderComputeItem
from storage_config import (
    DIRPATH_LOGGING,
    DIRPATH_TEAM_MEMBER_DTO,
    DIRPATH_ZWIFT_FILES,
    DIRPATH_ZWIFTPOWER_90_DAY_BEST_FILES,
    DIRPATH_ZWIFTRACINGAPP_FILES,
    FILENAME_TEAM_MEMBER_DTO_JSON_LIST,
)

SAVE_FILENAME_STEM = "monotonicity_of_composite_curve_fit_analysis"

TRANSITION_TABLE_HEADERS = ["Rider", "Delta Sprint -> CP-W' (w)", "Delta CP-W' -> Endurance (w)"]


def _format_transitions_table(riders: list[RiderComputeItem]) -> str:
    """Tabulate the riders in the order given; shared by both _print_all_transitions_from_* functions."""
    table: list[list[object]] = [
        [
            rider.name,
            f"{round(rider.get_delta_watts_at_sprint_to_cp_w_prime_boundary(), 1)}",
            f"{round(rider.get_delta_watts_at_cp_w_prime_to_endurance_boundary(), 1)}",
        ]
        for rider in riders
    ]
    return tabulate(table, headers=TRANSITION_TABLE_HEADERS, tablefmt="plain", disable_numparse=True)


def _load_rider_compute_items_and_names_of_active_racers() -> tuple[dict[str, RiderComputeItem], dict[str, str]]:
    start_time = time.time()
    rider_repository: RepositoryOfRiders = RepositoryOfRiders()
    rider_repository.populate_repository(
        None,
        DIRPATH_ZWIFT_FILES,
        DIRPATH_ZWIFTRACINGAPP_FILES,
        DIRPATH_ZWIFTPOWER_90_DAY_BEST_FILES,
        DIRPATH_TEAM_MEMBER_DTO,
        FILENAME_TEAM_MEMBER_DTO_JSON_LIST,
        None,
    )
    elapsed = time.time() - start_time
    print(f"\nrider_repository populated in: {format_elapsed_seconds_for_display(elapsed)}")
    print(f"ended up with {rider_repository.get_count_of_rider_compute_items()} active racers.")

    active_racers = rider_repository.get_rider_compute_items_by_zwift_id(None)
    zwift_ids_of_active_racers: list[str] = list(active_racers.keys())
    names_by_zwift_id: dict[str, str] = {zwift_id: item.name for zwift_id, item in active_racers.items()}

    # An empty ID list would make the repository return every rider, not none
    if not zwift_ids_of_active_racers:
        return {}, names_by_zwift_id

    return rider_repository.get_rider_compute_items_by_zwift_id(zwift_ids_of_active_racers), names_by_zwift_id


def _find_transition_from_sprint_to_cp_w_prime_watts(all_riders: list[RiderComputeItem]) -> list[RiderComputeItem]:
    """Largest problems first. A positive answer is non-monotonic and therefore problem."""
    non_monotonic_rinders = [r for r in all_riders if r.get_delta_watts_at_sprint_to_cp_w_prime_boundary() > 0]
    return sorted(
        non_monotonic_rinders,
        key=lambda r: r.get_delta_watts_at_sprint_to_cp_w_prime_boundary(),
        reverse=False,
    )


def _find_transition_from_cp_w_prime_to_endurance_watts(all_riders: list[RiderComputeItem]) -> list[RiderComputeItem]:
    """Largest problems first. A positive answer is non-monotonic and therefore problem."""
    non_monotonic_rinders = [r for r in all_riders if r.get_delta_watts_at_cp_w_prime_to_endurance_boundary() > 0]
    return sorted(
        non_monotonic_rinders,
        key=lambda r: r.get_delta_watts_at_cp_w_prime_to_endurance_boundary(),
        reverse=False,
    )


def _print_all_transitions_from_sprint_to_cp_w_prime(riders: list[RiderComputeItem]) -> None:
    """Print the riders in the order given."""
    print("\n\nRiders with non-monotonic transitions from Sprint to CP W' (Watts) (>0 is bad):")
    if len(riders) == 0:
        print("Success! No riders found with non-monotonic transitions from Sprint to CP W' (Watts).")
    else:
        print(f"Found {len(riders)} riders with non-monotonic transitions from Sprint to CP W' (Watts).")
        print(_format_transitions_table(riders))


def _print_all_transitions_from_cp_w_prime_to_endurance(riders: list[RiderComputeItem]) -> None:
    """Print the riders in the order given."""
    print("\n\nRiders with non-monotonic transitions from CP W' to Endurance (Watts) (>0 is bad):")
    if len(riders) == 0:
        print("Success! No riders found with non-monotonic transitions from CP W' to Endurance (Watts).")
    else:
        print(f"Found {len(riders)} riders with non-monotonic transitions from CP W' to Endurance (Watts).")
        print(_format_transitions_table(riders))


def main() -> None:
    """
    Main function to run the monotonicty anlysis for the composite curve fit.
    """
    validate_dirpaths_and_filenames()
    dict_of_compute_items_by_zwift_id, _names_by_zwift_id = _load_rider_compute_items_and_names_of_active_racers()
    list_of_compute_items = list(dict_of_compute_items_by_zwift_id.values())

    print(
        f"\nWorking. Evaluating monotonicty for {len(dict_of_compute_items_by_zwift_id)} riders. This will take a while..."
    )
    _print_all_transitions_from_sprint_to_cp_w_prime(
        _find_transition_from_sprint_to_cp_w_prime_watts(list_of_compute_items)
    )
    _print_all_transitions_from_cp_w_prime_to_endurance(
        _find_transition_from_cp_w_prime_to_endurance_watts(list_of_compute_items)
    )


# main runner
if __name__ == "__main__":
    import logging

    from application_exceptions import AlertMessageError
    from json_logging import log_event, setup_json_logging
    from storage_config import DIRPATH_LOGGING

    setup_json_logging(DIRPATH_LOGGING)
    logger = logging.getLogger()

    try:
        start_time = time.time()
        main()
        end_time = time.time()
        success_msg = f"Success: main execution completed successfully in {end_time - start_time:.2f} seconds."
        log_event(logger, message=success_msg, level=logging.INFO)
        print(f"\n{success_msg}\n")
    except AlertMessageError as alert_err:
        log_event(logger, message=alert_err.message, level=logging.INFO, exception=alert_err)
        print(f"\n{alert_err.message}\n")
    except Exception as ex:
        log_event(
            logger, message=f"Unhandled Exception: {ex}", level=logging.ERROR, exception=ex
        )  # Pass the original exception object
        print(f"\nUnhandled Exception: {ex}\n\nPlease check the logs for details.\n\nDirpath: {DIRPATH_LOGGING}\n\n")
