import logging

from astrodb_utils import build_db_from_json
from astrodb_utils.publications import (
    ingest_publication,
    find_publication,
    check_ads_token,
)

logging.getLogger("astrodb_utils").setLevel(logging.INFO)
logger = logging.getLogger(__name__)
logger.setLevel(logging.INFO)
logging.basicConfig(format="%(levelname)s - %(message)s")

SAVE_DB = True  # set True only after a clean dry run, on explicit user confirmation

SETTINGS_FILE = "database.toml"

# No ADS token is configured in this environment, so ingest with ignore_ads=True and
# supply reference/description/doi by hand for each entry.
IGNORE_ADS = not check_ads_token()
if IGNORE_ADS:
    logger.warning(
        "No ADS token found — ingesting with ignore_ads=True. "
        "Each publication must include a 'reference' shortname; "
        "bibcode/description will NOT be auto-fetched."
    )

# Resolved from the BONES archive spreadsheet's TITLE/VOREF columns (17 references
# used by the 69 sources that have a populated Reference column), plus one DOI
# (Schn20) supplied directly by the user since the sheet only had a placeholder there.
PUBLICATIONS = [
    {"reference": "Bard14", "doi": "10.1088/0004-637X/794/2/143",
     "description": "SpeX Spectroscopy of Unresolved Very Low Mass Binaries. II. Identification of 14 Candidate Binaries with Late-M/Early-L and T Dwarf Components"},
    {"reference": "Burg04.2856", "doi": "10.1086/383549",
     "description": "The 2MASS Wide-Field T Dwarf Search. III. Seven New T Dwarfs and Other Cool Dwarf Discoveries"},
    {"reference": "Burg04.73", "doi": "10.1086/425418",
     "description": "Discovery of a Second L Subdwarf in the Two Micron All Sky Survey"},
    {"reference": "Burg06.1485", "doi": "10.1086/504375",
     "description": "Discovery of the Coolest Extreme Subdwarf"},
    {"reference": "Burg09.148", "doi": "10.1088/0004-637X/697/1/148",
     "description": "Optical and Near-Infrared Spectroscopy of the L Subdwarf SDSS J125637.13-022452.4"},
    {"reference": "Burg10.2448", "doi": "10.1088/0004-6256/139/6/2448",
     "description": "ULAS J141623.94+134836.3: A Blue T Dwarf Companion to a Blue L Dwarf"},
    {"reference": "Burg25.79", "doi": "10.3847/1538-4357/adb39f",
     "description": "New Cold Subdwarf Discoveries from Backyard Worlds and a Metallicity Classification System for T Subdwarfs"},
    {"reference": "Burn14", "doi": "10.1093/mnras/stu184",
     "description": "The discovery of a T6.5 subdwarf"},
    {"reference": "Cush09", "doi": "10.1088/0004-637X/696/1/986",
     "description": "2MASS J06164006-6407194: The First Outer Halo L Subdwarf"},
    {"reference": "Grec19", "doi": "10.3847/1538-3881/ab3ebe",
     "description": "Spectroscopic Follow-up of Discoveries from the NEOWISE Proper Motion Survey"},
    {"reference": "Kirk10", "doi": "10.1088/0067-0049/190/1/100",
     "description": "Discoveries from a Near-infrared Proper Motion Survey Using Multi-epoch Two Micron All-Sky Survey Data"},
    {"reference": "Kirk14", "doi": "10.1088/0004-637X/783/2/122",
     "description": "The AllWISE Motion Survey and the Quest for Cold Subdwarfs"},
    {"reference": "Kirk16", "doi": "10.3847/0067-0049/224/2/36",
     "description": "The AllWISE Motion Survey, Part 2"},
    {"reference": "Luhm14.126", "doi": "10.1088/0004-637X/787/2/126",
     "description": "Characterization of High Proper Motion Objects from the Wide-field Infrared Survey Explorer"},
    {"reference": "Mace13.36", "doi": "10.1088/0004-637X/777/1/36",
     "description": "The Exemplar T8 Subdwarf Companion of Wolf 1130"},
    {"reference": "Meis21", "doi": "10.3847/1538-4357/ac013c",
     "description": "New Candidate Extreme T Subdwarfs from the Backyard Worlds: Planet 9 Citizen Science Project"},
    {"reference": "Schn20", "doi": "10.3847/1538-4357/ab9a40",
     "description": "WISEA J041451.67-585456.7 and WISEA J181006.18-101000.5: The First Extreme T-type Subdwarfs?"},
]

db = build_db_from_json(settings_file=SETTINGS_FILE)

added = already_present = failed = 0
for pub in PUBLICATIONS:
    doi = pub.get("doi")
    bibcode = pub.get("bibcode")
    reference = pub.get("reference")
    label = reference or doi or bibcode

    found, result = find_publication(db, reference=reference, doi=doi, bibcode=bibcode)
    if found:
        already_present += 1
        logger.info(f"Already present, skipping: {label} ({result})")
        continue

    try:
        ingest_publication(
            db,
            doi=doi,
            bibcode=bibcode,
            reference=reference,
            description=pub.get("description"),
            ignore_ads=IGNORE_ADS,
        )
        added += 1
        logger.info(f"Ingested: {label}")
    except Exception as e:
        failed += 1
        logger.warning(f"Failed to ingest {label}: {e}")

logger.info(
    f"Done: {added} added, {already_present} already present, {failed} failed "
    f"out of {len(PUBLICATIONS)} publications"
)

if SAVE_DB:
    db.save_database(directory="data/")
    logger.info("Database saved.")
else:
    logger.info(
        "Dry run complete — NOT saved. Set SAVE_DB = True to write the database to JSON files."
    )
