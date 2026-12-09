"""Banking integration, statement uploads first (TIS-001 13.3).

13.3 orders the MVP: statement uploads first, authorized read-only feeds where
suitable, normalized statement data, no stored banking passwords, no unrestricted
payment functions. This module is the upload half: it turns a CSV statement into
normalized rows and refuses what it cannot read rather than guessing.
"""
from app.integrations.banking.statements import (
    StatementFormatError,
    StatementRow,
    StatementUpload,
    parse_statement_csv,
)

__all__ = ["StatementRow", "StatementUpload", "StatementFormatError", "parse_statement_csv"]
