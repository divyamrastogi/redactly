"""Repro tests for redact_transactions.py (the legacy single-provider path).

Run from the repo root:
    pytest practice/test_redact_transactions.py -v

Each test builds a tiny one-page PDF with PyMuPDF, runs redact_transactions()
on it, and checks the output. The first test is a baseline that should PASS;
the other four reproduce real bugs and FAIL on the current code.
"""
import os
import sys

import fitz  # PyMuPDF
import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))  # repo root
from redact_transactions import redact_transactions  # noqa: E402

SECTION = "Transaction Details"


def make_pdf(tmp_path, rows, name="statement.pdf"):
    """rows: list of rows; each row is a list of (x, text, dy) tuples.
    Rows are 18pt apart; dy nudges a single span down by that many points."""
    path = tmp_path / name
    doc = fitz.open()
    page = doc.new_page()
    y = 72
    for row in rows:
        for x, text, dy in row:
            page.insert_text((x, y + dy), text, fontsize=10)
        y += 18
    doc.save(str(path))
    doc.close()
    return str(path)


def run(tmp_path, rows, keywords=("TESCO",)):
    path = make_pdf(tmp_path, rows)
    out_path, total = redact_transactions(path, SECTION, list(keywords), "out.pdf")
    text = fitz.open(out_path)[0].get_text()
    return text, total


HEADER = [[(72, SECTION, 0)]]
TESCO = [(72, "Jan 3", 0), (150, "TESCO STORES", 0), (400, "12.50", 0)]
UBER = [(72, "Jan 4", 0), (150, "UBER TRIP", 0), (400, "8.20", 0)]


def test_baseline_keeps_matching_row_and_redacts_the_rest(tmp_path):
    text, total = run(tmp_path, HEADER + [TESCO, UBER])
    assert "TESCO STORES" in text and "12.50" in text
    assert "UBER TRIP" not in text and "8.20" not in text
    assert total == pytest.approx(12.50)


def test_kept_credit_with_cr_suffix_does_not_crash(tmp_path):
    # Bug: the kept row's "3.00 CR" span survives redaction, then
    # calculate_remaining_transactions_total() calls float("3.00 CR").
    refund = [(72, "Jan 5", 0), (150, "TESCO REFUND", 0), (400, "3.00 CR", 0)]
    text, total = run(tmp_path, HEADER + [TESCO, refund])
    assert "TESCO REFUND" in text
    # Decide the intended rule before fixing: a credit should reduce the total.
    assert total == pytest.approx(12.50 - 3.00)


def test_pound_prefixed_amount_on_kept_row_is_kept(tmp_path):
    # Bug: "£4.10" matches CURRENCY_PATTERN, and that branch redacts it
    # without checking whether its row was whitelisted.
    express = [(72, "Jan 6", 0), (150, "TESCO EXPRESS", 0), (400, "£4.10", 0)]
    text, total = run(tmp_path, HEADER + [TESCO, express])
    assert "£4.10" in text
    assert total == pytest.approx(12.50 + 4.10)


def test_amount_slightly_below_description_still_counts_as_same_row(tmp_path):
    # Bug: rows are matched on int(y) within +/-1pt. An amount sitting 2pt
    # lower than its description (common with mixed fonts) is redacted.
    nudged = [(72, "Jan 3", 0), (150, "TESCO STORES", 0), (400, "12.50", 2)]
    text, total = run(tmp_path, HEADER + [nudged])
    assert "12.50" in text
    assert total == pytest.approx(12.50)


def test_percentage_is_not_treated_as_an_amount(tmp_path):
    # Bug: DECIMAL_PATTERN's (?!%) lookahead is defeated by backtracking:
    # on "24.95%" it matches "24.9", so the rate line is blacked out.
    rate = [[(72, "Purchase rate 24.95%", 0)]]
    text, _ = run(tmp_path, rate + HEADER + [TESCO])
    assert "24.95%" in text
