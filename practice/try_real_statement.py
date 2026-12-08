"""Run the legacy redact_transactions() on a real statement and show what
happens to credit (CR) lines.

Usage (from the repo root, venv active):
    python practice/try_real_statement.py ~/Downloads/statement.pdf "Transaction Details" REFUNDKEYWORD [MORE ...]

Keep the real PDF OUTSIDE the repo (or in the gitignored tests/e2e_statements/).
Output is written next to the input PDF.
"""
import logging
import os
import sys

import fitz

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))  # repo root

from redact_transactions import redact_transactions

logging.disable(logging.CRITICAL)  # the module logs every span; too noisy here

pdf, section, *keywords = sys.argv[1:]

# 1. Predict: how does each credit render? The outcome depends on this.
print("Spans mentioning CR (page, y, text):")
found = False
for pno, page in enumerate(fitz.open(pdf), start=1):
    for block in page.get_text("dict")["blocks"]:
        for line in block.get("lines", []):
            for span in line["spans"]:
                t = span["text"].strip()
                if t.upper().endswith("CR"):
                    found = True
                    kind = ("£ in same span -> expect REDACTED amount, no crash" if "£" in t
                            else "bare 'CR' span -> expect credit ADDED as positive, no crash" if t.upper() == "CR"
                            else "amount+CR, no £ -> expect CRASH if its row is kept")
                    print(f"  p{pno} y={span['bbox'][1]:.1f}  {t!r:20} {kind}")
if not found:
    print("  none found: this statement can't trigger the CR bug")

# 2. Run the real function.
try:
    out, total = redact_transactions(pdf, section, keywords, "redacted.pdf")
    print(f"\nNo crash. total={total:.2f}  output={out}")
except ValueError as e:
    print(f"\nCRASH reproduced: ValueError: {e}")
