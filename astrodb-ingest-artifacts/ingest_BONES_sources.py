import csv
import logging

from astrodb_utils import build_db_from_json
from astrodb_utils.sources import ingest_source, ingest_name

logging.getLogger("astrodb_utils").setLevel(logging.INFO)
logger = logging.getLogger(__name__)
logger.setLevel(logging.INFO)
logging.basicConfig(format="%(levelname)s - %(message)s")

SAVE_DB = True  # set True only after a clean dry run

SETTINGS_FILE = "database.toml"

db = build_db_from_json(settings_file=SETTINGS_FILE)

# --- Load data table ---
TABLE_PATH = "astrodb-ingest-artifacts/BONES_archive.csv"
with open(TABLE_PATH, newline="", encoding="utf-8") as f:
    data = list(csv.DictReader(f))
logger.info(f"Loaded {len(data)} rows from {TABLE_PATH}")

# --- Column mapping — confirmed in Steps 1-2 ---
SOURCE_COL = "NAME"          # required
REFERENCE_COL = "Reference"  # required — short key already matching Publications.reference
RA_COL = "RA"                # decimal degrees
DEC_COL = "DEC"              # decimal degrees

# Optional columns — not present in this table
EPOCH_COL = None
EQUINOX_COL = None
COMMENT_COL = None
OTHER_REF_COL = None

# --- DB schema column names (astrodb-template-db defaults) ---
RA_COL_NAME = "ra_deg"
DEC_COL_NAME = "dec_deg"
EPOCH_COL_NAME = "epoch_year"

# Only rows with a populated Reference are included in this pass (per user decision —
# the other 129 rows with blank Reference and the 3 Zhan17.2438/Zhan17.3040/Zhan18.2054
# rows are excluded and left for a later pass).
EXCLUDED_REFS = {"Zhan17.2438", "Zhan17.3040", "Zhan18.2054"}

# CWISE J033039.63-234845.6 did not resolve in SESAME/SIMBAD; per user instruction,
# ingest it under the name "LEHPM 1-3365" and record the CWISE designation as an alias.
NAME_OVERRIDES = {
    "CWISE J033039.63-234845.6": "LEHPM 1-3365",
}
ALIASES = {
    "LEHPM 1-3365": "CWISE J033039.63-234845.6",
}

sources_added = sources_skipped = 0
for row in data:
    reference = row[REFERENCE_COL].strip()
    if not reference or reference in EXCLUDED_REFS:
        continue

    # Normalize Unicode minus signs (U+2212) from the spreadsheet to ASCII hyphens.
    source_name = row[SOURCE_COL].replace("−", "-")
    source_name = NAME_OVERRIDES.get(source_name, source_name)

    try:
        ingest_source(
            db,
            source=source_name,
            reference=reference,
            ra=float(row[RA_COL]) if RA_COL else None,
            dec=float(row[DEC_COL]) if DEC_COL else None,
            epoch=row[EPOCH_COL] if EPOCH_COL else None,
            equinox=row[EQUINOX_COL] if EQUINOX_COL else None,
            other_reference=row[OTHER_REF_COL] if OTHER_REF_COL else None,
            comment=row[COMMENT_COL] if COMMENT_COL else None,
            ra_col_name=RA_COL_NAME,
            dec_col_name=DEC_COL_NAME,
            epoch_col_name=EPOCH_COL_NAME,
            raise_error=True,
        )
        if source_name in ALIASES:
            ingest_name(db, source=source_name, other_name=ALIASES[source_name])
        sources_added += 1
        logger.info(f"Ingested: {source_name}")
    except Exception as e:
        sources_skipped += 1
        logger.warning(f"Skipping {source_name}: {e}")

logger.info(
    f"Done: {sources_added} ingested, {sources_skipped} skipped "
    f"out of {sources_added + sources_skipped} attempted rows"
)

if SAVE_DB:
    db.save_database(directory="data/")
    logger.info("Database saved to data/")
else:
    logger.info(
        "Dry run complete — NOT saved. Set SAVE_DB = True to write the database to JSON files."
    )
