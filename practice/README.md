# Practice: bugs in the legacy redaction path

Interview drill material. This branch is not meant to be merged.

`redact_transactions.py` is imported by `app.py` but never called, so these
bugs don't affect the live site. They are real and reproducible by calling the
function directly.

## The bugs

| Test | What goes wrong |
| --- | --- |
| `test_kept_credit_with_cr_suffix_does_not_crash` | A kept `3.00CR` credit crashes the total: `float("3.00CR")` |
| `test_pound_prefixed_amount_on_kept_row_is_kept` | A kept row's `£4.10` is always redacted, so the total misses it |
| `test_amount_slightly_below_description_still_counts_as_same_row` | Rows match on y within ±1 pt; an amount 2 pt lower is redacted |
| `test_percentage_is_not_treated_as_an_amount` | Regex backtracking matches `24.9` in `24.95%`, so the rate line is blacked out |

`test_baseline_keeps_matching_row_and_redacts_the_rest` passes on the current code.

## Run it

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install PyMuPDF==1.27.2 pytest
pytest practice/test_redact_transactions.py -v     # expect 1 passed, 4 failed
```

Run a statement through the legacy function and see what happens to each CR line:

```bash
python practice/try_real_statement.py practice/statements/sample_statement_crash.pdf "Transaction Details" TESCO
```

## Sample statements

Synthetic, not real accounts. Each has the same five transactions; only the
£3.00 Tesco refund is printed differently. Keeping `TESCO`, the correct total
is 12.50 + 4.10 − 3.00 = **13.60**.

| File | Refund printed as | Current result |
| --- | --- | --- |
| `sample_statement_crash.pdf` | `3.00CR` | `ValueError` |
| `sample_statement_barclaycard_style.pdf` | `£3.00CR` | 16.60 (refund blacked out, ignored) |
| `sample_statement_hsbc_style.pdf` | `3.00` then `CR` | 19.60 (refund added, not subtracted) |

`output_*.pdf` are the redacted outputs from the two runs that finish.

The repo ignores `*.pdf` so real statements never get committed. These were
added with `git add -f`. Keep real statements in `tests/e2e_statements/`.

## The drill

1. Decide the rule first (should a credit reduce the total?) and write it down.
2. Fix one failing test at a time, rerunning the whole file after each fix.
3. The £ fix and the row-matching fix touch the same loop. Watch for one breaking the other.
4. Done means all three statements give 13.60.
