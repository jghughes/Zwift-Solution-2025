from jgh_data_roots import DIRPATH_FROM_DAVEK_ROOT, DIRPATH_STUFF_BY_JGH_ROOT

URL_OF_CLUB_MEMBERSHIP_LIST = "https://data.zsunr.com/riders/json/active_members.json"
URL_ROOT_FOR_ZWIFT_FILES = "https://data.zsunr.com/riders/json/zwift/"
URL_ROOT_FOR_ZWIFTPOWER_90_DAY_BEST_FILES = "https://data.zsunr.com/riders/json/zwiftpower/power-graph-watts/"
URL_ROOT_FOR_ZWIFTRACINGAPP_FILES = "https://data.zsunr.com/riders/json/zwiftracing-app-post/"

FOLDER_NAME_OF_CLUB_MEMBERSHIP_LIST = "membership-list"
FOLDER_NAME_ZWIFT_FILES = "zwift-files"
FOLDER_NAME_ZWIFTPOWER_90_DAY_BEST_FILES = "90-day-power-graph-watts-files"
FOLDER_NAME_ZWIFTRACINGAPP_FILES = "zwiftracing-app-files"

FILENAME_OF_CLUB_MEMBERSHIP_LIST = (
    "active_members.json"  # always ensure that this is identical to the filename portion of URL_OF_CLUB_MEMBERSHIP_LIST
)

_stuffByJghDirPathStem = DIRPATH_STUFF_BY_JGH_ROOT

DIRPATH_LOGGING = f"{_stuffByJghDirPathStem}/LOGGING/"

DIRPATH_CLUB_MEMBERSHIP_LIST = f"{DIRPATH_FROM_DAVEK_ROOT}/{FOLDER_NAME_OF_CLUB_MEMBERSHIP_LIST}/"

DIRPATH_ZWIFT_FILES = f"{DIRPATH_FROM_DAVEK_ROOT}/{FOLDER_NAME_ZWIFT_FILES}/"
DIRPATH_ZWIFTRACINGAPP_FILES = f"{DIRPATH_FROM_DAVEK_ROOT}/{FOLDER_NAME_ZWIFTRACINGAPP_FILES}/"
DIRPATH_ZWIFTPOWER_90_DAY_BEST_FILES = f"{DIRPATH_FROM_DAVEK_ROOT}/{FOLDER_NAME_ZWIFTPOWER_90_DAY_BEST_FILES}/"

DIRPATH_RIDER_COMPUTE_DTO = f"{_stuffByJghDirPathStem}/riderComputeDTO_by_jgh/"
DIRPATH_RIDER_STATS_DTO = f"{_stuffByJghDirPathStem}/riderStatsDTO_by_jgh/"
DIRPATH_TEAM_MEMBER_DTO = f"{_stuffByJghDirPathStem}/teamMemberDTO_by_jgh/"
DIRPATH_RIDER_ALIASES_DTO = f"{_stuffByJghDirPathStem}/riderAliasesDTO_by_jgh/"
DIRPATH_BRUTE_TTT_DOCS = f"{_stuffByJghDirPathStem}/brutePublicDocuments_by_jgh/"

DIRPATH_VISUAL_STUDIO_PYTHON_PROJECT = DIRPATH_RIDER_COMPUTE_DTO
DIRPATH_RUBBISH_SCRATCHPAD = f"{_stuffByJghDirPathStem}rubbish/"  # scratchpad for temporary files during development and everything else temporary

_riderDtoFileNamePrefix = "rider_compute_dto"
FILENAME_RIDER_COMPUTE_DTO_JSON_DICT = f"{_riderDtoFileNamePrefix}_as_dict.json"
FILENAME_RIDER_COMPUTE_DTO_JSON_LIST = f"{_riderDtoFileNamePrefix}_as_list.json"
FILENAME_RIDER_COMPUTE_DTO_XLSX_LIST = f"{_riderDtoFileNamePrefix}_as_list.xlsx"
FILENAME_RIDER_COMPUTE_DTO_CSV_LIST = f"{_riderDtoFileNamePrefix}_as_list.csv"

_riderStatsDtoFileNamePrefix = "rider_stats_dto"
FILENAME_RIDER_STATS_DTO_JSON_DICT = f"{_riderStatsDtoFileNamePrefix}_as_dict.json"
FILENAME_RIDER_STATS_DTO_JSON_LIST = f"{_riderStatsDtoFileNamePrefix}_as_list.json"
FILENAME_RIDER_STATS_DTO_XLSX_LIST = f"{_riderStatsDtoFileNamePrefix}_as_list.xlsx"
FILENAME_RIDER_STATS_DTO_CSV_LIST = f"{_riderStatsDtoFileNamePrefix}_as_list.csv"

FILENAME_ABRIDGED_RIDER_STATS_DTO_JSON_LIST = f"abridged_{FILENAME_RIDER_STATS_DTO_JSON_LIST}"
FILENAME_ABRIDGED_RIDER_STATS_DTO_XLSX_LIST = f"abridged_{FILENAME_RIDER_STATS_DTO_XLSX_LIST}"

_teamMemberDtoFileNamePrefix = "team_member_in_drs"
FILENAME_TEAM_MEMBER_DTO_JSON_DICT = f"{_teamMemberDtoFileNamePrefix}_as_dict.json"
FILENAME_TEAM_MEMBER_DTO_JSON_LIST = f"{_teamMemberDtoFileNamePrefix}_as_list.json"
FILENAME_TEAM_MEMBER_DTO_XLSX_LIST = f"{_teamMemberDtoFileNamePrefix}_as_list.xlsx"
FILENAME_TEAM_MEMBER_DTO_CSV_LIST = f"{_teamMemberDtoFileNamePrefix}_as_list.csv"

_riderAliasesDtoFileNamePrefix = "rider_aliases_dto"
FILENAME_RIDER_ALIASES_DTO_JSON_DICT = f"{_riderAliasesDtoFileNamePrefix}_as_dict.json"
FILENAME_RIDER_ALIASES_DTO_JSON_LIST = f"{_riderAliasesDtoFileNamePrefix}_as_list.json"
FILENAME_RIDER_ALIASES_DTO_XLSX_LIST = f"{_riderAliasesDtoFileNamePrefix}_as_list.xlsx"
FILENAME_RIDER_ALIASES_DTO_CSV_LIST = f"{_riderAliasesDtoFileNamePrefix}_as_list.csv"

# DIRPATH_TO_LOOK_FOR_TEAM_NAMES_PER_RIDER = r"C:\Users\johng\holding_pen\StuffForZsun\DIRT\13\generated"

AZURE_ACCOUNTNAME_ZSUN = "customerzsun"
AZURE_CONTAINERNAME_BRUTE = "brute"
AZURE_CONTAINERNAME_ZSUN = "zsun"
AZURE_CONTAINERNAME_ZSUN_BACK = "zsun-back"

AZURE_BLOBNAME_RIDER_COMPUTE_DTO_DICT = FILENAME_RIDER_COMPUTE_DTO_JSON_DICT
AZURE_BLOBNAME_RIDER_COMPUTE_DTO_LIST = FILENAME_RIDER_COMPUTE_DTO_JSON_LIST
AZURE_BLOBNAME_RIDER_COMPUTE_DTO_LIST_AS_CSV = FILENAME_RIDER_COMPUTE_DTO_CSV_LIST

AZURE_BLOBNAME_RIDER_STATS_DTO_DICT = FILENAME_RIDER_STATS_DTO_JSON_DICT
AZURE_BLOBNAME_RIDER_STATS_DTO_LIST = FILENAME_RIDER_STATS_DTO_JSON_LIST
AZURE_BLOBNAME_RIDER_STATS_DTO_LIST_AS_CSV = FILENAME_RIDER_STATS_DTO_CSV_LIST

AZURE_BLOBNAME_RIDER_ALIASES_DTO_DICT = FILENAME_RIDER_ALIASES_DTO_JSON_DICT
AZURE_BLOBNAME_RIDER_ALIASES_DTO_LIST = FILENAME_RIDER_ALIASES_DTO_JSON_LIST
AZURE_BLOBNAME_RIDER_ALIASES_DTO_LIST_AS_CSV = FILENAME_RIDER_ALIASES_DTO_CSV_LIST
