"""Generate docs/data-dictionary.md from the SQLAlchemy models.

Run from ``backend/``:  python3 scripts/generate_data_dictionary.py
The models are the same metadata Alembic migrates, so the dictionary cannot
drift from the schema without the script being re-run.
"""
import importlib
import os
import pathlib
import pkgutil
import sys

os.environ.setdefault("ENVIRONMENT", "development")
sys.path.insert(0, str(pathlib.Path(".").resolve()))

import app.modules  # noqa: E402
from app.core.database import Base  # noqa: E402

for module in pkgutil.iter_modules(app.modules.__path__):
    try:
        importlib.import_module(f"app.modules.{module.name}.models")
    except ModuleNotFoundError:
        pass

NOTES = {
    ("finance", "reporting_runs", "validation_status"): (
        "review state; exposed by the API as `review_status` (Founder decision, 2026-12-09)"
    ),
    ("finance", "reporting_runs", "release_status"): (
        "publication state; exposed by the API as `publication_status` (Founder decision, 2026-12-09)"
    ),
    ("finance", "account_code_mappings", "account_code"): (
        "supplied as data; the table ships empty because no document states a chart of accounts"
    ),
    ("finance", "transaction_staging", "journal_draft_id"): (
        "the entry a prepared transaction became; a second promotion is refused"
    ),
    ("finance", "transaction_staging", "transaction_status"): (
        "the founder's state machine (migration 0025): staged, mapping_required, "
        "ready_for_promotion, promoted, rejected, cancelled; no reference document "
        "states these values, and 'posted' is not one of them"
    ),
}

lines = [
    "# Data dictionary",
    "",
    "Generated from the SQLAlchemy models in `backend/app/modules/*/models.py`, which are the",
    "same metadata Alembic migrates. Regenerate with",
    "`python3 scripts/generate_data_dictionary.py` from `backend/`.",
    "",
    "Where the API and the database use different names, the difference is recorded in the",
    "Notes column and in `docs/api-contracts.md`. The reporting pair is the only such case today:",
    "the columns keep the build pack's names and the API speaks `review_status` and",
    "`publication_status`, translated in exactly one place (`ReportingRunOut`). Neither",
    "name means the report reached the client: sending it is not built.",
    "",
]
tables = list(Base.metadata.sorted_tables)
lines.append(f"Tables: {len(tables)}.")
lines.append("")
for table in tables:
    lines.append(f"## {table.schema}.{table.name}")
    lines.append("")
    lines.append("| Column | Type | Null | Key | Notes |")
    lines.append("|---|---|---|---|---|")
    for column in table.columns:
        type_name = column.type.__class__.__name__.upper()
        for attribute in ("length", "precision", "scale"):
            value = getattr(column.type, attribute, None)
            if value:
                type_name += f"({value})" if attribute == "length" else f"({value})"
                break
        key = "PK" if column.primary_key else ("FK" if column.foreign_keys else "")
        note = NOTES.get((table.schema, table.name, column.name), "")
        lines.append(
            f"| {column.name} | {type_name} | {'no' if not column.nullable else 'yes'} | {key} | {note} |"
        )
    lines.append("")
pathlib.Path(__file__).resolve().parents[2].joinpath("docs/data-dictionary.md").write_text("\n".join(lines) + "\n")
print("tables:", len(tables))
