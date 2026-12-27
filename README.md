# Synthetic US Bank Statement PDFs & Accounting CSV Benchmark (`v1.0.1`)

[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.25695826.svg)](https://doi.org/10.5281/zenodo.25695826)
[![Kaggle Dataset](https://img.shields.io/badge/Kaggle-Dataset-20BEFF?logo=kaggle&logoColor=white)](https://www.kaggle.com/datasets/shuhanup/us-bank-statement-pdfs-and-qboxero-csv-benchmark)
[![License: CC BY 4.0](https://img.shields.io/badge/License-CC_BY_4.0-lightgrey.svg)](https://creativecommons.org/licenses/by/4.0/)

A **100% synthetic, fictional** dataset of **18 US checking bank statement PDFs**, canonical integer-cent ground-truth manifests, reference **Excel**, **QuickBooks Online (3-column CSV)**, and **Xero (precoded CSV)** exports, intentionally broken CSV import fixtures, and a zero-dependency Python verifier (`verify_balance.py`).

- **Zenodo archive (DOI)**: https://doi.org/10.5281/zenodo.25695826
- **Kaggle mirror**: https://www.kaggle.com/datasets/shuhanup/us-bank-statement-pdfs-and-qboxero-csv-benchmark
- **GitHub releases**: https://github.com/SHUHANTIAN/us-bank-statement-samples/releases

Built for bookkeepers, accounting software engineers, and OCR/LLM benchmarkers who need realistic multi-bank US statement layouts and strict reconciliation fault cases without touching private customer financial documents.

> **Synthetic Data Notice**: Every institution layout imitation, account number, merchant string, date, and dollar figure in this repository is 100% fictional and generated programmatically. No real bank statement, customer name, or PII is included. Safe for CI pipelines, public benchmarks, and accounting import testing.

---

## Quickstart

Requires Python 3.9+ (standard library only — zero third-party packages):

```bash
python3 verify_balance.py
```

Expected output confirms:
- All **18 statements** against strict **0-cent** integer math (`opening_cents + sum(amount_cents) == printed_closing_cents`) and row-level running balances;
- Both intentional **month-to-month continuity gaps** (`2026-11-01..2026-11-30` and `2026-02-01..2026-02-28`);
- All **6 reference QuickBooks Online & Xero CSVs** (headers, `MM/DD/YYYY` dates, signed amounts, formula-injection safety, and exact integer-cent sum parity);
- All **3 broken CSV fixtures** intentionally failing validation.

---

## Repository Structure

```text
us-bank-statement-samples/
├── README.md
├── LICENSE                              # Creative Commons Attribution 4.0 (CC-BY-4.0)
├── CITATION.cff                         # GitHub citation metadata
├── .zenodo.json                         # Zenodo archive metadata
├── dataset-metadata.json                # Kaggle dataset metadata
├── verify_balance.py                    # Zero-dependency stdlib verifier
├── pdfs/                                # 18 synthetic US checking statement PDFs
├── ground-truth/
│   ├── truth.json                       # Canonical integer-cent ground truth for all 18 PDFs
│   ├── reconciliation_benchmark.csv     # 18-row benchmark manifest (Kaggle preview friendly)
│   └── all_transactions_truth.csv       # 175 flat clean transactions across clean statements
└── accounting-exports/
    ├── excel/                           # 4-tab workbooks (Summary, All Transactions, per-month, Reconciliation)
    ├── qbo-3col-csv/                    # QuickBooks Online 3-column CSVs (Date, Description, Amount)
    ├── xero-csv/                        # Xero precoded CSVs (*Date, *Amount, Payee, Description, Reference, Check Number)
    ├── standard-csv/                    # Normalized audit CSVs with Money In/Out, Balance, Page, Check
    └── bad-csv-examples/                # 3 intentionally malformed QBO/Xero CSVs for validator tests
```

---

## 18-PDF Reconciliation Benchmark Table

All amounts in USD; exact arithmetic in `ground-truth/truth.json` uses **integer cents** with **0-cent tolerance**.

| File | Layout Style | Period | Pages | Tx | Opening | Printed Closing | Expected Status | Failure / Edge Case |
|---|---|---|---:|---:|---:|---:|---|---|
| `pdfs/chase_2026-09.pdf` | Chase-style | `2026-09-01..09-30` | 1 | 26 | `$5,123.45` | `$27,316.75` | `passed` | Month 1 of continuity batch (`...4321`) |
| `pdfs/chase_2026-10.pdf` | Chase-style | `2026-10-01..10-31` | 1 | 30 | `$27,316.75` | `$43,803.20` | `passed` | Month 2 (`...4321`); Nov missing next |
| `pdfs/chase_2026-12.pdf` | Chase-style | `2026-12-01..12-31` | 1 | 22 | `$7,777.00` | `$22,026.42` | `passed` | Triggers **missing Nov 2026** gap warning |
| `pdfs/chase_yearend.pdf` | Chase-style | `2026-12-16..2027-01-15` | 1 | 18 | `$2,500.00` | `$9,310.08` | `passed` | Cross-year `MM/DD` date rollover |
| `pdfs/bofa_2026-11.pdf` | BofA-style | `2026-11-01..11-30` | 2 | 28 | `$8,450.00` | `$26,917.77` | `passed` | Section totals + 2-col daily ledger balances |
| `pdfs/wellsfargo_2026-11.pdf` | Wells Fargo-style | `2026-11-01..11-30` | 2 | 32 | `$1,200.50` | `$20,182.85` | `passed` | Split unsigned Deposits/Withdrawals + EOD balance |
| `pdfs/creditunion_2026-11.pdf` | Generic Credit Union | `2026-11-01..11-30` | 1 | 16 | `$642.10` | `-$1,912.96` | `passed` | Unknown layout text PDF (Debit/Credit cols) |
| `pdfs/creditunion_scanned.pdf` | Generic Credit Union (Scan) | `2026-11-01..11-30` | 1 | 16 | `$642.10` | `-$1,912.96` | `passed` | Image-only rasterized scan (OCR/VLM test) |
| `pdfs/case_a_clean_balanced.pdf` | Chase-style | `2026-01-01..01-31` | 1 | 2 | `$1,000.00` | `$1,100.00` | `passed` | Minimal clean baseline |
| `pdfs/case_b_jan.pdf` | Chase-style | `2026-01-01..01-31` | 1 | 2 | `$1,000.00` | `$1,100.00` | `passed` | Continuity pair (`...0102`) Jan |
| `pdfs/case_b_mar.pdf` | Chase-style | `2026-03-01..03-31` | 1 | 1 | `$1,100.00` | `$1,200.00` | `passed` | Continuity pair (`...0102`): **missing Feb 2026** even though balances connect |
| `pdfs/case_c_closing_off_10.pdf` | Chase-style | `2026-01-01..01-31` | 1 | 2 | `$1,000.00` | `$1,110.00` | `failed` | Rows pass, printed closing off by `-$10.00` |
| `pdfs/case_d_1cent_mismatch.pdf` | Chase-style | `2026-01-01..01-31` | 1 | 2 | `$1,000.00` | `$1,100.01` | `failed` | Off by `-$0.01` — verifies strict 0-cent check |
| `pdfs/case_e_flipped_sign.pdf` | Chase-style | `2026-01-01..01-31` | 1 | 2 | `$1,000.00` | `$1,100.00` | `failed` | Deposit (`+$250`) mis-signed as `-$250` (`-$500.00` diff) |
| `pdfs/case_f_corrupt_running_balance.pdf` | Chase-style | `2026-11-01..11-30` | 1 | 20 | `$3,000.00` | `$1,009.61` | `failed` | Totals balance, row 7 running balance corrupted `+$100.00` |
| `pdfs/case_g_missing_row.pdf` | Chase-style | `2026-01-01..01-31` | 1 | 1 | `$1,000.00` | `$1,100.00` | `failed` | Dropped transaction (`+$150.00` totals mismatch) |
| `pdfs/case_h_no_running_balance.pdf` | Chase-style | `2026-01-01..01-31` | 1 | 2 | `$1,000.00` | `$1,100.00` | `passed` | Valid statement with no running balance column |
| `pdfs/case_i_offsetting_blindspot.pdf` | Chase-style | `2026-01-01..01-31` | 1 | 2 | `$1,000.00` | `$1,100.00` | `passed` | **Documented math blind spot**: `+$50`/`-$50` offsetting errors without running balances still tie out |

---

## Pure-Code Reconciliation Math Specification

When building or auditing a bank statement parser (rule-based or LLM/VLM), never rely on a model self-reporting "verified". Run deterministic integer-cent checks across four layers:

1. **Totals Tie-Out (0-cent tolerance)**: `opening_cents + sum(amount_cents) == printed_closing_cents`. Catches dropped rows (`case_g`), flipped signs (`case_e`), and even single-cent misreads (`case_d`).
2. **Row Running Balance / Daily Ledger Balance**: Recompute cumulative running balance row by row (Chase-style) or end-of-day (BofA / Wells Fargo-style) whenever the statement prints balances. Pinpoints exact corrupted lines (`case_f`) even when overall totals still agree.
3. **Section Subtotals**: When a statement prints separate summary totals (e.g., Total Deposits, Total Withdrawals, Total Checks), verify each section sum independently.
4. **Cross-Month Continuity**: Group statements by bank + account last-4 digits and sort by period. Flag date gaps (even when closing balance equals next opening balance, as in `case_b_jan.pdf` → `case_b_mar.pdf`!) and opening/closing balance jumps (`chase_2026-10.pdf` → `chase_2026-12.pdf`).

> **Why human review still matters**: `case_i_offsetting_blindspot.pdf` illustrates the mathematical boundary of balance verification—two equal and opposite misreads (`+$50.00` and `-$50.00`) on a statement without running balances still sum to the exact closing balance. Dates and merchant descriptions also require spot-checking before filing.

---

## QuickBooks Online & Xero CSV Format Reference

### QuickBooks Online (3-Column CSV — `accounting-exports/qbo-3col-csv/`)
- **Exact headers**: `Date,Description,Amount`
- **Date format**: `MM/DD/YYYY` (4-digit year, zero-padded)
- **Amount format**: Single signed decimal column (`250.00` for inflows, `-150.00` for outflows); no `$` symbols, no thousands commas, no `$0.00` placeholder rows.
- **Safety**: ASCII-normalized descriptions, leading `=`, `+`, `-`, `@` neutralized against spreadsheet formula injection.

### Xero Precoded Bank Statement CSV (`accounting-exports/xero-csv/`)
- **Exact headers**: `*Date,*Amount,Payee,Description,Reference,Check Number` (asterisks on `*Date` and `*Amount` are required by Xero's template)
- **Date format**: `MM/DD/YYYY` (US organizations)
- **Amount format**: Signed decimal (`250.00` / `-150.00`), no `$0.00` rows.

### Intentionally Broken CSV Fixtures (`accounting-exports/bad-csv-examples/`)
Use these three files to test CSV import validators:
- `bad_qbo_date_and_currency.csv` — mixed date formats (`2026/01/05`, `1/18/26`) plus `$` symbols and commas inside amounts.
- `bad_qbo_split_debit_credit_zeros.csv` — non-standard `Credit Amount` / `Debit Amount` headers, `0.00` cells, and an unescaped `=HYPERLINK(...)` formula injection payload.
- `bad_xero_missing_headers.csv` — missing required `*` prefixes on `Date`/`Amount`, ISO date format mismatch, and a `$0.00` row.

---

## Maintained By & Related Free Resources

Maintained by **[BalanceXL Team](https://balancexl.com/)** — pure-code balance-verified US checking/savings statement conversion for bookkeepers.

- **Free browser-only CSV validator (zero upload, no signup)**: [BalanceXL QBO & Xero CSV Format Checker](https://balancexl.com/tools/qbo-xero-csv-checker) — drop any file from `accounting-exports/bad-csv-examples/` to inspect row-level QBO/Xero import diagnostics locally in your browser.
- **Technical Guides**:
  - [How to Reconcile Converted Bank Statements in Excel](https://balancexl.com/guides/reconcile-converted-bank-statement)
  - [Combine Multiple Bank Statements into One Excel Workbook](https://balancexl.com/combine-bank-statements-to-excel)
  - [Convert PDF Bank Statements to QuickBooks Online CSV](https://balancexl.com/bank-statement-to-quickbooks-online)
  - [Convert PDF Bank Statements to Xero CSV](https://balancexl.com/bank-statement-to-xero)

---

## License & Citation

Licensed under **Creative Commons Attribution 4.0 International (`CC-BY-4.0`)**. See [LICENSE](LICENSE).

```bibtex
@dataset{balancexl_us_bank_statement_samples_2026,
  author       = {{BalanceXL Team}},
  title        = {Synthetic US Bank Statement PDFs, Reconciliation Benchmarks, and QuickBooks Online / Xero Reference CSV Dataset},
  year         = 2026,
  month        = dec,
  version      = {1.0.0},
  publisher    = {Zenodo / GitHub / BalanceXL},
  doi          = {10.5281/zenodo.25695826},
  url          = {https://doi.org/10.5281/zenodo.25695826},
  note         = {GitHub: https://github.com/SHUHANTIAN/us-bank-statement-samples | Kaggle: https://www.kaggle.com/datasets/shuhanup/us-bank-statement-pdfs-and-qboxero-csv-benchmark | Maintained by BalanceXL (https://balancexl.com). Licensed under CC-BY-4.0.}
}
```
