"""Statement upload normalization (TIS-001 13.3).

13.3 starts banking with statement uploads and normalized statement data. What
these tests hold it to: our own field names mapped from the caller's header, no
bank hard-coded, and a row that cannot be read refused with its line number rather
than dropped - a silently skipped statement row is a wrong balance later.
"""
from __future__ import annotations

from datetime import date
from decimal import Decimal

import pytest

from app.integrations.banking import StatementFormatError, parse_statement_csv

COLUMNS = {"posted_on": "Date", "description": "Description", "amount": "Amount"}

HEADER = "Date,Description,Amount\n"


def test_a_plain_statement_normalizes_into_rows():
    upload = parse_statement_csv(
        HEADER + "2026-01-02,Coffee,-12.50\n2026-01-03,Client payment,1500.00\n",
        columns=COLUMNS,
    )
    assert len(upload) == 2
    assert upload.rows[0].posted_on == date(2026, 1, 2)
    assert upload.rows[0].description == "Coffee"
    assert upload.rows[0].amount == Decimal("-12.50")
    assert upload.total == Decimal("1487.50")
    # Nothing was stated about currency or reference, so nothing is invented.
    assert upload.rows[0].currency is None
    assert upload.rows[0].reference is None
    assert upload.currency is None


def test_the_column_names_are_the_callers_not_a_banks():
    upload = parse_statement_csv(
        "transaction_date,narrative,value\n31/01/2026,Rent,-4000,00\n".replace(",00", ".00"),
        columns={"posted_on": "transaction_date", "description": "narrative", "amount": "value"},
    )
    assert upload.rows[0].posted_on == date(2026, 1, 31)
    assert upload.rows[0].amount == Decimal("-4000.00")


def test_thousands_separators_and_a_trailing_minus_are_read():
    upload = parse_statement_csv(
        HEADER + '2026-02-01,"Transfer, out","1,250.00-"\n', columns=COLUMNS
    )
    assert upload.rows[0].amount == Decimal("-1250.00")


def test_a_row_it_cannot_read_is_refused_with_its_line():
    with pytest.raises(StatementFormatError) as caught:
        parse_statement_csv(HEADER + "2026-01-02,Coffee,-12.50\nnot-a-date,Tea,-3\n", columns=COLUMNS)
    assert caught.value.line == 3
    assert "not-a-date" in str(caught.value)


def test_an_unmapped_required_field_is_refused_before_any_row_is_read():
    with pytest.raises(StatementFormatError):
        parse_statement_csv(HEADER, columns={"posted_on": "Date", "description": "Description"})


def test_a_header_the_file_does_not_carry_is_refused():
    with pytest.raises(StatementFormatError):
        parse_statement_csv(HEADER + "2026-01-02,Coffee,-12.50\n", columns={**COLUMNS, "amount": "Value"})


def test_blank_lines_are_skipped_but_an_empty_statement_is_refused():
    upload = parse_statement_csv(HEADER + "2026-01-02,Coffee,-12.50\n\n", columns=COLUMNS)
    assert len(upload) == 1
    with pytest.raises(StatementFormatError):
        parse_statement_csv(HEADER, columns=COLUMNS)


def test_currency_is_read_when_the_file_has_it_and_mixes_are_refused():
    upload = parse_statement_csv(
        "Date,Description,Amount,Currency\n2026-01-02,Coffee,-12.50,egp\n",
        columns={**COLUMNS, "currency": "Currency"},
    )
    assert upload.rows[0].currency == "EGP"
    assert upload.currency == "EGP"
    with pytest.raises(StatementFormatError):
        parse_statement_csv(
            "Date,Description,Amount,Currency\n"
            "2026-01-02,Coffee,-12.50,EGP\n2026-01-03,Tea,-3.00,USD\n",
            columns={**COLUMNS, "currency": "Currency"},
        )


def test_a_binary_upload_that_is_not_text_is_refused():
    with pytest.raises(StatementFormatError):
        parse_statement_csv(b"\xff\xfe\x00bad", columns=COLUMNS)
