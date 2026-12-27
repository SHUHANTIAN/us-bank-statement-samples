#!/usr/bin/env python3
"""Standalone stdlib-only verifier for the synthetic US bank statement dataset.

Usage:
  python3 verify_balance.py

Verifies:
1. Integer-cent balance math (0-cent tolerance) on all 18 ground-truth statements.
2. Row-level running balance checks whenever printed_balance_cents is present.
3. Cross-month continuity gap detection (Nov 2026 and Feb 2026 intentional gaps).
4. QuickBooks Online 3-column CSV and Xero precoded CSV headers, dates, amounts,
   formula-injection safety, and exact integer-cent sum parity with truth.json.
5. All 3 bad-csv-examples intentionally fail validation.
"""
from __future__ import annotations

import csv
import json
import re
import sys
from collections import defaultdict
from datetime import date, timedelta
from decimal import Decimal, InvalidOperation
from pathlib import Path

ROOT = Path(__file__).resolve().parent
DATE_US_RE = re.compile(r"^\d{2}/\d{2}/\d{4}$")
CLEAN_AMT_RE = re.compile(r"^-?\d+\.\d{2}$")
QBO_HEADERS = ["Date", "Description", "Amount"]
XERO_HEADERS = ["*Date", "*Amount", "Payee", "Description", "Reference", "Check Number"]


def to_cents(val: str) -> int:
    d = Decimal(val)
    if d.as_tuple().exponent != -2:
        raise ValueError(f"Not exact 2 decimal places: {val!r}")
    return int((d * 100).to_integral_exact())


def check_truth(truth: dict) -> list[str]:
    errors: list[str] = []
    stmts = truth["statements"]
    print(f"=== 1. Ground-Truth Reconciliation ({len(stmts)} statements, tolerance=0 cents) ===")
    for s in stmts:
        opening = s["opening_cents"]
        printed_closing = s["printed_closing_cents"]
        computed_closing = opening + sum(t["amount_cents"] for t in s["transactions"])
        totals_ok = computed_closing == printed_closing

        running_ok = True
        bal = opening
        bad_row_idx = None
        for idx, t in enumerate(s["transactions"]):
            bal += t["amount_cents"]
            pb = t.get("printed_balance_cents")
            if pb is not None and pb != bal:
                running_ok = False
                bad_row_idx = idx
                break

        status = "passed" if (totals_ok and running_ok) else "failed"
        ok_match = status == s["expected_status"]
        tag = "PASS" if ok_match else "FAIL"
        detail = f"status={status} (expected={s['expected_status']})"
        if not totals_ok:
            detail += f", diff={computed_closing - printed_closing}c"
        if not running_ok:
            detail += f", row_mismatch_at={bad_row_idx}"
        if s["expected_failure_mode"] == "known_blind_spot_offsetting_error":
            detail += " [blind spot documented]"
        print(f"  [{tag}] {s['file']:<36} {detail}")
        if not ok_match:
            errors.append(f"{s['file']}: got {status}, expected {s['expected_status']}")
    return errors


def check_continuity(truth: dict) -> list[str]:
    print("\n=== 2. Month-to-Month Continuity Check ===")
    groups = defaultdict(list)
    for s in truth["statements"]:
        groups[s["continuity_group"]].append(s)

    found_gaps = []
    for grp, items in sorted(groups.items()):
        if len(items) < 2:
            continue
        ordered = sorted(items, key=lambda x: x["period_start"])
        for a, b in zip(ordered, ordered[1:]):
            end_a = date.fromisoformat(a["period_end"])
            start_b = date.fromisoformat(b["period_start"])
            if start_b > end_a + timedelta(days=1):
                gap_s = (end_a + timedelta(days=1)).isoformat()
                gap_e = (start_b - timedelta(days=1)).isoformat()
                found_gaps.append((grp, a["file"], b["file"], gap_s, gap_e))
                print(f"  [GAP ] group={grp:<12} {a['file']} -> {b['file']} missing {gap_s}..{gap_e}")

    expected = {
        (g["continuity_group"], g["from_file"], g["to_file"], g["gap_start"], g["gap_end"])
        for g in truth["expected_continuity_gaps"]
    }
    if set(found_gaps) != expected:
        return [f"Continuity gap mismatch: found={found_gaps}, expected={sorted(expected)}"]
    print(f"  [PASS] Matched {len(expected)} expected intentional gaps.")
    return []


def validate_accounting_csv(path: Path, kind: str) -> tuple[list[str], int, int]:
    """Validate a QBO 3-col or Xero precoded CSV. Returns (errors, row_count, sum_cents)."""
    errs: list[str] = []
    total_cents = 0
    row_count = 0
    with path.open("r", encoding="utf-8-sig", newline="") as f:
        r = csv.reader(f)
        try:
            header = next(r)
        except StopIteration:
            return ["Empty CSV"], 0, 0

        expected_header = QBO_HEADERS if kind == "qbo" else XERO_HEADERS
        if header != expected_header:
            errs.append(f"Header mismatch: got {header}, expected {expected_header}")

        date_idx = 0
        amt_idx = 2 if kind == "qbo" else 1
        desc_idx = 1 if kind == "qbo" else 3

        for line_no, row in enumerate(r, start=2):
            row_count += 1
            if len(row) != len(expected_header):
                errs.append(f"Line {line_no}: expected {len(expected_header)} columns, got {len(row)}")
                continue
            dt = row[date_idx].strip()
            if not DATE_US_RE.match(dt):
                errs.append(f"Line {line_no}: invalid MM/DD/YYYY date {dt!r}")
            amt_raw = row[amt_idx].strip()
            if not CLEAN_AMT_RE.match(amt_raw):
                errs.append(f"Line {line_no}: non-clean amount {amt_raw!r}")
            else:
                try:
                    c = to_cents(amt_raw)
                    if c == 0:
                        errs.append(f"Line {line_no}: $0.00 row rejected by importers")
                    total_cents += c
                except (InvalidOperation, ValueError) as exc:
                    errs.append(f"Line {line_no}: {exc}")
            desc = row[desc_idx]
            stripped = desc.lstrip(" ")
            if stripped and stripped[0] in ("=", "+", "-", "@"):
                errs.append(f"Line {line_no}: unescaped spreadsheet formula prefix in description")
    return errs, row_count, total_cents


def check_exports(truth: dict) -> list[str]:
    print("\n=== 3. Reference Accounting CSV Exports ===")
    errors: list[str] = []
    by_file = {s["file"]: s for s in truth["statements"]}
    expected_sums = {
        "chase_multi_month": sum(sum(t["amount_cents"] for t in by_file[n]["transactions"]) for n in ("chase_2026-09.pdf", "chase_2026-10.pdf", "chase_2026-12.pdf")),
        "bofa_2026-11": sum(t["amount_cents"] for t in by_file["bofa_2026-11.pdf"]["transactions"]),
        "wellsfargo_2026-11": sum(t["amount_cents"] for t in by_file["wellsfargo_2026-11.pdf"]["transactions"]),
    }

    for folder, kind, suffix in (
        (ROOT / "accounting-exports" / "qbo-3col-csv", "qbo", "_qbo.csv"),
        (ROOT / "accounting-exports" / "xero-csv", "xero", "_xero.csv"),
    ):
        for prefix, exp_sum in expected_sums.items():
            p = folder / f"{prefix}{suffix}"
            errs, count, got_sum = validate_accounting_csv(p, kind)
            if got_sum != exp_sum:
                errs.append(f"Sum mismatch: got {got_sum}c, expected {exp_sum}c")
            tag = "PASS" if not errs else "FAIL"
            print(f"  [{tag}] {p.relative_to(ROOT)} (rows={count}, net={got_sum / 100:.2f})")
            errors.extend([f"{p.name}: {e}" for e in errs])

    print("\n=== 4. Broken CSV Fixtures (Must Intentionally Fail) ===")
    bad_dir = ROOT / "accounting-exports" / "bad-csv-examples"
    for fname, kind in (
        ("bad_qbo_date_and_currency.csv", "qbo"),
        ("bad_qbo_split_debit_credit_zeros.csv", "qbo"),
        ("bad_xero_missing_headers.csv", "xero"),
    ):
        p = bad_dir / fname
        errs, _, _ = validate_accounting_csv(p, kind)
        if not errs:
            print(f"  [FAIL] {fname} unexpectedly passed validation!")
            errors.append(f"{fname}: expected validation errors, got none")
        else:
            print(f"  [PASS] {fname} caught {len(errs)} expected errors")
    return errors


def main() -> int:
    truth = json.loads((ROOT / "ground-truth" / "truth.json").read_text(encoding="utf-8"))
    errors = []
    errors.extend(check_truth(truth))
    errors.extend(check_continuity(truth))
    errors.extend(check_exports(truth))
    print("")
    if errors:
        print(f"FAILED with {len(errors)} error(s):")
        for e in errors:
            print(f"  - {e}")
        return 1
    print("ALL CHECKS PASSED (18 statements, 2 continuity gaps, 6 clean CSVs, 3 broken CSV fixtures).")
    return 0


if __name__ == "__main__":
    sys.exit(main())
