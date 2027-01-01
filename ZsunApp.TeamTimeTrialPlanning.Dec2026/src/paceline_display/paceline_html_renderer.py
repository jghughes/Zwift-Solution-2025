"""
Renders paceline plans as HTML using Jinja2 templates.

The HTML lives in the templates folder next to this module:
        templates/one_page_summary.html        - the complete page
        templates/paceline_plan_fragment.html  - one plan: captions, rider table, optional footnotes

This module only prepares the data (the models below) and calls the generic
HtmlTemplateRenderer from html_template_rendering. It does no file saving or uploading.
"""

from dataclasses import dataclass
from functools import cache, lru_cache
from pathlib import Path

import pandas as pd

from file_reading_and_writing import read_text_from_path
from html_template_rendering import HtmlTemplateRenderer
from number_and_time_formatting import format_timestamp_as_yyyy_mm_dd
from paceline_display_objects import (
    PacelinePlanCollectionDisplayObject,
    PacelinePlanDisplayObject,
)
from paceline_plan_type_enum import PacelinePlanTypeEnum

TEMPLATE_DIRPATH = Path(__file__).parent / "templates"
FILEPATH_OF_PACELINE_PLAN_SUMMARY_CSS = str(Path(__file__).parent / "paceline_plan_summary.css")
FILEPATH_OF_PACELINE_PLAN_FOOTNOTES_HTML = str(Path(__file__).parent / "footnotes.html")
TEMPLATE_NAME_ONE_PAGE_SUMMARY = "one_page_summary.html"
TEMPLATE_NAME_PLAN_FRAGMENT = "paceline_plan_fragment.html"

DISPLAY_ORDER_OF_PACELINE_PLANS: list[PacelinePlanTypeEnum] = [
    PacelinePlanTypeEnum.THIRTY_SECOND_PULL,
    PacelinePlanTypeEnum.SIXTY_SECOND_PULL,
    PacelinePlanTypeEnum.BALANCED_INTENSITY,
    PacelinePlanTypeEnum.EVERYBODY_PULL_HARD,
    PacelinePlanTypeEnum.FASTEST,
    PacelinePlanTypeEnum.FASTEST_STRONGEST_FIVE,
    PacelinePlanTypeEnum.FASTEST_STRONGEST_FOUR,
]

DICT_OF_SAVE_FILE_NAMES_FOR_PACELINE_PLANS: dict[PacelinePlanTypeEnum, str] = {
    PacelinePlanTypeEnum.THIRTY_SECOND_PULL: "01_no_drop_thirty_second_pulls.html",
    PacelinePlanTypeEnum.SIXTY_SECOND_PULL: "02_no_drop_one_minute_pulls.html",
    PacelinePlanTypeEnum.BALANCED_INTENSITY: "03_no_drop_most_balanced_intensity.html",
    PacelinePlanTypeEnum.EVERYBODY_PULL_HARD: "04_no_drop_hardest_intensity.html",
    PacelinePlanTypeEnum.FASTEST: "05_fastest_full_team.html",
    PacelinePlanTypeEnum.FASTEST_STRONGEST_FIVE: "06_fastest_strongest_five_riders.html",
    PacelinePlanTypeEnum.FASTEST_STRONGEST_FOUR: "07_fastest_strongest_four_riders.html",
}

RIDER_TABLE_COLUMN_HEADERS: list[str] = [
    "#",
    "Name<sup>1,2</sup>",
    "Race Cat",
    "Pull<sup>3</sup>",
    "pull 2nd 3rd 4th",
    "zFTP v pull<sup>4</sup>",
    "Ave power",
    "NP<sup>5</sup>",
    "IF<sup>6</sup>",
    "Limit<sup>7</sup>",
]


# ===========================
# Template models. Field names are the variable names used in the templates.
# ===========================


@dataclass(frozen=True)
class PacelinePlanFragmentTemplateData:
    caption_left: str
    caption_right: str
    table_html: str
    footnotes_html: str = ""
    css: str = ""  # leave empty when the fragment is embedded in a page that already has the css


@dataclass(frozen=True)
class OnePageSummaryTemplateData:
    title: str
    css: str
    footnotes_html: str
    plan_fragments: list[str]


# ===========================
# Helpers
# ===========================


@lru_cache(maxsize=1)
def _get_renderer() -> HtmlTemplateRenderer:
    return HtmlTemplateRenderer(TEMPLATE_DIRPATH)


def format_save_filename_for_document_of_single_paceline_plan(team_name: str, plan_type: PacelinePlanTypeEnum) -> str:
    created: str = format_timestamp_as_yyyy_mm_dd()
    suffix = DICT_OF_SAVE_FILE_NAMES_FOR_PACELINE_PLANS.get(plan_type, "unknown_paceline_plan_type.html")
    answer = f"{created}_{team_name}_{suffix}"
    return answer


def make_filename_for_one_page_summary_html_doc(team_name: str) -> str:
    created: str = format_timestamp_as_yyyy_mm_dd()
    return f"{created}_{team_name}.html"


def _make_rider_table_html(plan_display_object: PacelinePlanDisplayObject) -> str:
    rows_of_data: list[list[object]] = [
        [
            z.index,
            rider.name,
            z.pretty_concatenated_racing_cat_descriptor,
            z.pretty_pull,
            z.pretty_p1_2_3_4_w,
            z.pretty_pull_comparison,
            z.pretty_average_watts,
            z.pretty_normalized_power_watts,
            z.pretty_intensity_factor,
            z.pretty_effort_constraint_violation_reason,
        ]
        for rider, z in plan_display_object.rider_contributions_display_objects.items()
    ]
    df = pd.DataFrame(rows_of_data, columns=RIDER_TABLE_COLUMN_HEADERS)
    return df.to_html(
        index=False,
        border=1,
        classes=["rider-table"],
        escape=False,  # the column headers contain <sup> markup
    )


# ===========================
# Public functions
# ===========================


def _format_single_paceline_plan_as_html_fragment(
    plan_display_object: PacelinePlanDisplayObject,
    html_footnotes: str = "",
    css: str = "",
) -> str:
    """
    Render one plan as an HTML fragment (no <html> or <head>). Pass css only for a standalone fragment.
    """
    # fmt: off
    model = PacelinePlanFragmentTemplateData(
        caption_left   = plan_display_object.display_caption_left_aligned,
        caption_right  = plan_display_object.display_caption_right_aligned,
        table_html     = _make_rider_table_html(plan_display_object),
        footnotes_html = html_footnotes,
        css            = css,
    )
    # fmt: on
    return _get_renderer().render(TEMPLATE_NAME_PLAN_FRAGMENT, model)


@cache
def _read_asset_text(filepath: str) -> str:
    """Read a css or footnotes asset file once and cache it; used by format_paceline_plans_as_one_page_html_doc."""
    return read_text_from_path(Path(filepath))


def format_paceline_plans_as_one_page_html_doc(
    plan_collection_display_object: PacelinePlanCollectionDisplayObject,
) -> str:
    """
    Render all plans in the collection as one complete HTML page. The css and footnotes
    are read from the asset files next to this module.
    """
    plan_fragments = [
        _format_single_paceline_plan_as_html_fragment(plan)
        for plan_type in DISPLAY_ORDER_OF_PACELINE_PLANS
        if (plan := plan_collection_display_object.dict_of_plans[plan_type]).rider_contributions_display_objects
    ]
    # fmt: off
    model = OnePageSummaryTemplateData(
        title          = plan_collection_display_object.caption,
        css            = _read_asset_text(FILEPATH_OF_PACELINE_PLAN_SUMMARY_CSS),
        footnotes_html = _read_asset_text(FILEPATH_OF_PACELINE_PLAN_FOOTNOTES_HTML),
        plan_fragments = plan_fragments,
    )
    # fmt: on
    return _get_renderer().render(TEMPLATE_NAME_ONE_PAGE_SUMMARY, model)
