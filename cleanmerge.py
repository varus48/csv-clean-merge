#!/usr/bin/env python3
"""
CSV/Excel Clean & Merge – CLI (with fuzzy date parsing)

- Cleans, standardizes, de-duplicates and merges CSV/XLSX files.
- Robust date parsing: tries pandas first, then falls back to dateutil (fuzzy).
- Default date interpretation is US/English (month-first). Output format is configurable.

Usage example:
    python cleanmerge.py --in data1.csv data2.xlsx --out output.xlsx \
        --key email --keep last --strip --lower-cols email \
        --date-cols created_at --date-format "%Y-%m-%d" --drop-cols notes
"""

from __future__ import annotations
import argparse
import sys
from pathlib import Path
from typing import List, Optional, Tuple, Dict, Any

import pandas as pd
from dateutil import parser as dtparser  # fuzzy fallback

# ----------------------------- I/O -----------------------------------------

def _read_any(path: Path) -> pd.DataFrame:
    suf = path.suffix.lower()
    if suf in (".csv", ".tsv"):
        sep = "," if suf == ".csv" else "\t"
        return pd.read_csv(path, sep=sep, dtype=str, keep_default_na=False)
    elif suf in (".xlsx", ".xls"):
        return pd.read_excel(path, dtype=str)
    else:
        raise ValueError(f"Unsupported format: {path.suffix}")

def _write_any(df: pd.DataFrame, path: Path) -> None:
    suf = path.suffix.lower()
    if suf == ".csv":
        df.to_csv(path, index=False)
    elif suf in (".xlsx", ".xls"):
        df.to_excel(path, index=False)
    else:
        raise ValueError("Output extension must be .csv or .xlsx")

# ----------------------------- Cleaning utils ------------------------------

def _normalize_headers(df: pd.DataFrame) -> pd.DataFrame:
    out = df.copy()
    out.columns = (
        out.columns.str.strip()
        .str.replace(r"\s+", "_", regex=True)
        .str.normalize("NFKD").str.encode("ascii", errors="ignore").str.decode("ascii")
        .str.lower()
    )
    return out

def _strip_all(df: pd.DataFrame) -> pd.DataFrame:
    out = df.copy()
    for c in out.columns:
        out[c] = out[c].astype(str).str.strip()
    return out

def _lower_cols(df: pd.DataFrame, cols: List[str]) -> pd.DataFrame:
    out = df.copy()
    for c in cols:
        if c in out.columns:
            out[c] = out[c].astype(str).str.lower()
    return out

def _sanitize_strftime(fmt: str) -> str:
    return (
        fmt.replace("%0m", "%m")
           .replace("%0d", "%d")
           .replace("%-m", "%m")
           .replace("%-d", "%d")
           .strip()
    )

def _date_parse_columns(
    df: pd.DataFrame,
    cols: List[str],
    fmt: str,
) -> pd.DataFrame:
    """
    Robust date parsing (US/English by default):
    1) pandas.to_datetime with month-first
    2) fallback to dateutil.parser.parse(fuzzy=True)
    """
    fmt = _sanitize_strftime(fmt)
    out = df.copy()
    for c in cols:
        if c not in out.columns:
            continue

        s = out[c].astype(str).str.strip().replace({"": pd.NA, "nan": pd.NA, "NaT": pd.NA})

        # Step 1: pandas
        parsed = pd.to_datetime(
            s, errors="coerce", dayfirst=False, infer_datetime_format=True
        )

        # Step 2: dateutil fallback where pandas failed
        bad_mask = parsed.isna()
        if bad_mask.any():
            fixed = []
            for val in s[bad_mask]:
                try:
                    dt = dtparser.parse(str(val), fuzzy=True, dayfirst=False)
                    fixed.append(dt)
                except Exception:
                    fixed.append(pd.NaT)
            parsed.loc[bad_mask] = fixed

        out[c] = parsed.dt.strftime(fmt)
    return out

# ----------------------------- Pipeline ------------------------------------

def clean_merge(
    inputs: List[Path],
    key: Optional[str],
    keep: str,
    strip: bool,
    lower_cols: List[str],
    date_cols: List[str],
    date_fmt: str,
    drop_cols: List[str],
) -> Tuple[pd.DataFrame, Dict[str, Any]]:
    frames: List[pd.DataFrame] = []
    stats: Dict[str, Any] = {"files": [], "rows_in": 0, "rows_dedup": 0}

    for p in inputs:
        df = _read_any(p)
        df = _normalize_headers(df)
        frames.append(df)
        stats["files"].append({"file": str(p), "rows": len(df)})
        stats["rows_in"] += len(df)

    if not frames:
        raise ValueError("No valid input files.")

    df = pd.concat(frames, ignore_index=True, sort=False).fillna("")

    if strip:
        df = _strip_all(df)
    if lower_cols:
        df = _lower_cols(df, lower_cols)
    if date_cols:
        df = _date_parse_columns(df, date_cols, date_fmt)
    if drop_cols:
        drop_cols = [c for c in drop_cols if c in df.columns]
        df = df.drop(columns=drop_cols)

    if key and key in df.columns:
        before = len(df)
        df = df.drop_duplicates(subset=[key], keep=keep)
        stats["rows_dedup"] = before - len(df)
    else:
        stats["rows_dedup"] = 0

    cols = list(df.columns)
    if key and key in cols:
        cols = [key] + [c for c in cols if c != key]
        df = df[cols]

    return df, stats

# ----------------------------- CLI -----------------------------------------

def parse_args(argv: List[str]) -> argparse.Namespace:
    p = argparse.ArgumentParser(
        description="Clean, standardize, de-duplicate and merge CSV/XLSX files (fuzzy date parsing).",
        formatter_class=argparse.ArgumentDefaultsHelpFormatter,
    )
    p.add_argument("--in", dest="inputs", nargs="+", required=True, help="Input CSV/XLSX files")
    p.add_argument("--out", dest="out", required=True, help="Output file (.csv or .xlsx)")
    p.add_argument("--key", dest="key", default=None, help="Key column for de-duplication (e.g., email)")
    p.add_argument("--keep", choices=["first", "last"], default="first", help="Which duplicate to keep")
    p.add_argument("--strip", action="store_true", help="Trim whitespace in all cells")
    p.add_argument("--lower-cols", nargs="*", default=[], help="Columns to force lowercase (e.g., email name)")
    p.add_argument("--date-cols", nargs="*", default=[], help="Date columns to normalize")
    p.add_argument("--date-format", default="%Y-%m-%d", help="Destination date format (strftime)")
    p.add_argument("--drop-cols", nargs="*", default=[], help="Columns to drop")
    return p.parse_args(argv)

def main(argv: List[str] | None = None) -> int:
    ns = parse_args(argv or sys.argv[1:])
    inputs = [Path(x) for x in ns.inputs]
    out = Path(ns.out)

    df, stats = clean_merge(
        inputs=inputs,
        key=ns.key,
        keep=ns.keep,
        strip=ns.strip,
        lower_cols=ns.lower_cols,
        date_cols=ns.date_cols,
        date_fmt=ns.date_format,
        drop_cols=ns.drop_cols,
    )

    _write_any(df, out)

    report = out.with_suffix("")
    report = Path(f"{report}.report.txt")
    with report.open("w", encoding="utf-8") as f:
        f.write("Report – CSV/Excel Clean & Merge\n")
        f.write(f"Files read: {len(stats['files'])}\n")
        for a in stats["files"]:
            f.write(f" - {a['file']} ({a['rows']} rows)\n")
        f.write(f"Total rows read: {stats['rows_in']}\n")
        f.write(f"Removed by de-duplication: {stats['rows_dedup']}\n")
        f.write(f"Final rows: {len(df)}\n")

    print(f"✅ Output written to: {out}")
    print(f"🧾 Report: {report}")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
