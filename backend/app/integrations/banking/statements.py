"""Normalize an uploaded CSV bank statement.

The column names are ours, not a bank's: a caller passes the mapping from its own
header to the fields below, so nothing about a particular bank is hard-coded. A row
this cannot read is refused with the line number, because a silently skipped row in
a bank statement is a wrong balance later.
"""
from __future__ import annotations

import csv
import io
from dataclasses import dataclass, field
from datetime import date, datetime
from decimal import Decimal, InvalidOperation


class StatementFormatError(ValueError):
    """The upload cannot be read as a statement. Carries the line it failed on."""

    def __init__(self, message: str, line: int | None = None) -> None:
        super().__init__(f"line {line}: {message}" if line else message)
        self.line = line


@dataclass(frozen=True)
class StatementRow:
    posted_on: date
    description: str
    amount: Decimal
    currency: str | None = None
    reference: str | None = None


@dataclass(frozen=True)
class StatementUpload:
    rows: list[StatementRow] = field(default_factory=list)
    currency: str | None = None

    @property
    def total(self) -> Decimal:
        return sum((row.amount for row in self.rows), Decimal("0"))

    def __len__(self) -> int:
        return len(self.rows)


def _parse_date(value: str) -> date:
    text = value.strip()
    for shape in ("%Y-%m-%d", "%d/%m/%Y", "%d-%m-%Y"):
        try:
            return datetime.strptime(text, shape).date()
        except ValueError:
            continue
    raise StatementFormatError(f"unreadable date {text!r}")


def _parse_amount(value: str) -> Decimal:
    text = value.strip().replace(" ", "")
    if not text:
        raise StatementFormatError("empty amount")
    # Thousands separators and a trailing minus are how statements commonly arrive.
    negative = text.endswith("-")
    if negative:
        text = text[:-1]
    text = text.replace(",", "")
    try:
        amount = Decimal(text)
    except InvalidOperation:
        raise StatementFormatError(f"unreadable amount {value!r}") from None
    return -amount if negative else amount


def parse_statement_csv(payload: bytes | str, *, columns: dict[str, str]) -> StatementUpload:
    """Read a CSV statement using ``columns``: our field name -> the file's header.

    ``posted_on``, ``description`` and ``amount`` are required. ``currency`` and
    ``reference`` are optional and stay None when the file does not carry them.
    """
    missing = {"posted_on", "description", "amount"} - set(columns)
    if missing:
        raise StatementFormatError(f"no column mapped for {', '.join(sorted(missing))}")

    if isinstance(payload, bytes):
        try:
            text = payload.decode("utf-8-sig")
        except UnicodeDecodeError:
            raise StatementFormatError("the upload is not UTF-8 text") from None
    else:
        text = payload

    reader = csv.DictReader(io.StringIO(text))
    if not reader.fieldnames:
        raise StatementFormatError("the upload has no header row")
    header = {name.strip(): name for name in reader.fieldnames if name}
    for field_name, column in columns.items():
        if column not in header:
            raise StatementFormatError(f"the header has no column {column!r} for {field_name}")

    rows: list[StatementRow] = []
    # DictReader starts at line 2, so the line it fails on is its own row count.
    for line, raw in enumerate(reader, start=2):
        if not any((value or "").strip() for value in raw.values()):
            continue  # a blank line is not a statement row
        try:
            posted_on = _parse_date(raw[header[columns["posted_on"]]] or "")
            description = (raw[header[columns["description"]]] or "").strip()
            if not description:
                raise StatementFormatError("empty description")
            amount = _parse_amount(raw[header[columns["amount"]]] or "")
        except StatementFormatError as error:
            raise StatementFormatError(str(error), line=line) from None
        currency = None
        if "currency" in columns:
            currency = (raw[header[columns["currency"]]] or "").strip().upper() or None
            if currency is not None and len(currency) != 3:
                raise StatementFormatError(f"unreadable currency {currency!r}", line=line)
        reference = None
        if "reference" in columns:
            reference = (raw[header[columns["reference"]]] or "").strip() or None
        rows.append(
            StatementRow(
                posted_on=posted_on,
                description=description,
                amount=amount,
                currency=currency,
                reference=reference,
            )
        )

    if not rows:
        raise StatementFormatError("the upload has no statement rows")
    currencies = {row.currency for row in rows if row.currency}
    if len(currencies) > 1:
        raise StatementFormatError(f"the upload mixes currencies: {', '.join(sorted(currencies))}")
    return StatementUpload(rows=rows, currency=next(iter(currencies), None))
