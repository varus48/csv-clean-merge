#!/usr/bin/env python3
"""
CSV/Excel Clean & Merge – Streamlit GUI (English-only)
- Cleans, de-duplicates, normalizes, and exports CSV/XLSX
- Date format presets + sanitizer
- Robust date parsing: pandas first, dateutil(fuzzy) fallback
"""

from __future__ import annotations
import io
from typing import List
import pandas as pd
import streamlit as st
from dateutil import parser as dtparser  # fuzzy fallback

# ----------------------------- Utilities -----------------------------------

def read_file(name: str, buf: bytes) -> pd.DataFrame:
    name = name.lower()
    if name.endswith((".csv", ".tsv")):
        sep = "," if name.endswith(".csv") else "\t"
        return pd.read_csv(io.BytesIO(buf), sep=sep, dtype=str, keep_default_na=False)
    elif name.endswith((".xlsx", ".xls")):
        return pd.read_excel(io.BytesIO(buf), dtype=str)
    else:
        raise ValueError(f"Unsupported file format: {name}")

def normalize_headers(df: pd.DataFrame) -> pd.DataFrame:
    out = df.copy()
    out.columns = (
        out.columns.str.strip()
        .str.replace(r"\s+", "_", regex=True)
        .str.normalize("NFKD").str.encode("ascii", errors="ignore").str.decode("ascii")
        .str.lower()
    )
    return out

def strip_all(df: pd.DataFrame) -> pd.DataFrame:
    out = df.copy()
    for c in out.columns:
        out[c] = out[c].astype(str).str.strip()
    return out

def lower_columns(df: pd.DataFrame, cols: List[str]) -> pd.DataFrame:
    out = df.copy()
    for c in cols:
        if c in out.columns:
            out[c] = out[c].astype(str).str.lower()
    return out

def sanitize_strftime(fmt: str) -> str:
    return (
        fmt.replace("%0m", "%m")
           .replace("%0d", "%d")
           .replace("%-m", "%m")
           .replace("%-d", "%d")
           .strip()
    )

def date_parse_columns(df: pd.DataFrame, cols: List[str], fmt: str) -> pd.DataFrame:
    """
    Robust date parsing (US/English):
    1) pandas.to_datetime (month-first)
    2) dateutil.parser.parse(fuzzy=True) fallback
    """
    fmt = sanitize_strftime(fmt)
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

# ----------------------------- App ----------------------------------------

st.set_page_config(page_title="Clean & Merge GUI", layout="wide")
st.title("🧹 CSV/Excel Clean & Merge – GUI")
st.write("Upload one or more CSV/XLSX files, choose options, and export the results.")

uploaded_files = st.file_uploader(
    "Select files (CSV/XLSX)",
    type=["csv", "tsv", "xlsx", "xls"],
    accept_multiple_files=True
)

if not uploaded_files:
    st.info("Please upload at least one file to start.")
    st.stop()

frames, file_stats = [], []
for f in uploaded_files:
    data = f.read()
    df = read_file(f.name, data)
    df = normalize_headers(df)
    frames.append(df)
    file_stats.append({"file": f.name, "rows": len(df)})

raw_df = pd.concat(frames, ignore_index=True, sort=False).fillna("")

with st.expander("Preview (after header normalization)"):
    st.dataframe(raw_df.head(50), use_container_width=True)

st.subheader("Cleaning options")
col1, col2, col3 = st.columns(3)

with col1:
    do_strip = st.checkbox("Trim whitespace", value=True)
    keep = st.selectbox("Duplicates – keep", options=["first", "last"], index=0)

with col2:
    columns = list(raw_df.columns)
    key_column = st.selectbox("Key column for de-duplication (optional)", options=["(none)"] + columns)
    drop_columns = st.multiselect("Columns to drop", options=columns)

with col3:
    lower_cols = st.multiselect("Force lowercase in", options=columns)
    date_cols = st.multiselect("Normalize dates in", options=columns)
    preset = st.selectbox(
        "Date format preset",
        ["ISO (YYYY-MM-DD)", "US (MM/DD/YYYY)", "EU (DD/MM/YYYY)", "Custom"],
        index=0
    )
    if preset == "ISO (YYYY-MM-DD)":
        date_fmt = "%Y-%m-%d"
    elif preset == "US (MM/DD/YYYY)":
        date_fmt = "%m/%d/%Y"
    elif preset == "EU (DD/MM/YYYY)":
        date_fmt = "%d/%m/%Y"
    else:
        date_fmt = st.text_input("Custom date format (strftime)", value="%Y-%m-%d")
    date_fmt = sanitize_strftime(date_fmt)
    st.caption(f"Using format: `{date_fmt}`")

# Apply
output_df = raw_df.copy()
if do_strip:
    output_df = strip_all(output_df)
if lower_cols:
    output_df = lower_columns(output_df, lower_cols)
if date_cols:
    output_df = date_parse_columns(output_df, date_cols, date_fmt)
if drop_columns:
    drop_columns = [c for c in drop_columns if c in output_df.columns]
    output_df = output_df.drop(columns=drop_columns)

removed = 0
if key_column and key_column != "(none)" and key_column in output_df.columns:
    before = len(output_df)
    output_df = output_df.drop_duplicates(subset=[key_column], keep=keep)
    removed = before - len(output_df)

st.success(f"Rows in: {len(raw_df)} | Removed by de-duplication: {removed} | Final rows: {len(output_df)}")

# Quick samples + invalids
if date_cols:
    sample_col = date_cols[0]
    samples = list(output_df[sample_col].dropna().unique())[:5]
    st.info(f"Sample parsed dates from `{sample_col}`: {samples if samples else '—'}")

    invalid_mask = pd.Series(False, index=output_df.index)
    for c in date_cols:
        invalid_mask |= output_df[c].isna() | (output_df[c] == "")
    bad_rows = output_df[invalid_mask]
    if not bad_rows.empty:
        st.warning(f"{len(bad_rows)} rows have empty/invalid dates after parsing.")
        with st.expander("Show rows with invalid dates"):
            st.dataframe(bad_rows.head(200), use_container_width=True)

with st.expander("Result preview"):
    st.dataframe(output_df.head(50), use_container_width=True)

# Export
st.subheader("Export")
export_fmt = st.radio("Format", ["CSV", "XLSX"], horizontal=True)
if export_fmt == "CSV":
    csv_buf = output_df.to_csv(index=False).encode("utf-8")
    st.download_button("⬇️ Download CSV", data=csv_buf, file_name="result.csv", mime="text/csv")
else:
    xls_buf = io.BytesIO()
    with pd.ExcelWriter(xls_buf, engine="openpyxl") as writer:
        output_df.to_excel(writer, index=False, sheet_name="data")
    st.download_button(
        "⬇️ Download XLSX",
        data=xls_buf.getvalue(),
        file_name="result.xlsx",
        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    )

# Report
report_lines = [
    "Report – CSV/Excel Clean & Merge",
    f"Files read: {len(file_stats)}",
]
for f in file_stats:
    report_lines.append(f" - {f['file']} ({f['rows']} rows)")
report_lines += [
    f"Total rows read: {len(raw_df)}",
    f"Removed by de-duplication: {removed}",
    f"Final rows: {len(output_df)}",
]
report_buf = "\n".join(report_lines).encode("utf-8")
st.download_button("🧾 Download report (.txt)", data=report_buf, file_name="clean_merge_report.txt", mime="text/plain")


