from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd


BAY_ORDER = ["DSB", "XMB", "QZB", "MZB", "XHB", "LYB", "SSB"]
KEY_FIELDS = [
    "cell_id",
    "bay_id",
    "bay_name",
    "lon",
    "lat",
    "year",
    "month",
    "date",
    "chl_a_geo_mean",
    "n_chl_days",
]
DROP_TECHNICAL_COLUMNS = ["system:index", ".geo"]


def root_dir() -> Path:
    return Path(__file__).resolve().parent


def out_dir() -> Path:
    path = root_dir() / "output_2003_2024_topjournal"
    path.mkdir(parents=True, exist_ok=True)
    for sub in ["data", "tables", "reports", "figures", "gis", "models", "scripts"]:
        (path / sub).mkdir(parents=True, exist_ok=True)
    return path


def find_old_csv() -> Path:
    candidates = [
        root_dir() / "data" / "raw" / "fujian_chla_monthly_dataset_2003_2019.csv",
        root_dir() / "gee数据集" / "fujian_chla_monthly_dataset_2003_2019.csv",
        root_dir() / "fujian_chla_monthly_dataset_2003_2019.csv",
    ]
    for path in candidates:
        if path.exists():
            return path
    raise FileNotFoundError("Could not locate fujian_chla_monthly_dataset_2003_2019.csv")


def find_new_csvs() -> list[Path]:
    base = out_dir() / "input_new_gee"
    candidates = sorted(base.glob("fujian_chla_monthly_dataset_20*.csv"))
    if not candidates:
        candidates = sorted(root_dir().glob("**/fujian_chla_monthly_dataset_20*.csv"))
    wanted = [path for path in candidates if path.stem[-4:].isdigit() and 2020 <= int(path.stem[-4:]) <= 2024]
    if len(wanted) < 5:
        raise FileNotFoundError("Could not locate all 2020-2024 annual Chl-a CSV files")
    return wanted


def standardize(df: pd.DataFrame) -> pd.DataFrame:
    out = df.copy()
    out.columns = [str(col).strip() for col in out.columns]
    for col in ["year", "month", "n_chl_days", "days_in_month", "n_valid_chla_days_total"]:
        if col in out.columns:
            out[col] = pd.to_numeric(out[col], errors="coerce")
    for col in [
        "chl_a_geo_mean",
        "chl_a_baseline",
        "lon",
        "lat",
        "sst_c",
        "air_temp_c",
        "precip_mm",
        "u10_ms",
        "v10_ms",
        "wind_speed_ms",
        "dist_to_mouth_km",
        "bay_area_km2",
        "water_fraction_2km",
        "built_share_pct_2000_10km",
        "built_share_pct_2015_10km",
        "built_growth_pp_2000_2015_10km",
    ]:
        if col in out.columns:
            out[col] = pd.to_numeric(out[col], errors="coerce")
    if "date" in out.columns:
        out["date"] = pd.to_datetime(out["date"], errors="coerce").dt.strftime("%Y-%m-%d")
    for col in ["cell_id", "bay_id", "bay_name", "bay_name_cn"]:
        if col in out.columns:
            out[col] = out[col].astype("string")
    return out


def invalid_mask(df: pd.DataFrame) -> pd.Series:
    mask = pd.Series(False, index=df.index)
    if "chl_a_geo_mean" in df.columns:
        mask |= df["chl_a_geo_mean"].isna() | (df["chl_a_geo_mean"] <= 0)
    if "n_chl_days" in df.columns:
        mask |= df["n_chl_days"].isna() | (df["n_chl_days"] < 0)
    if "month" in df.columns:
        mask |= df["month"].isna() | ~df["month"].between(1, 12)
    if {"lon", "lat"}.issubset(df.columns):
        mask |= df["lon"].isna() | df["lat"].isna()
        mask |= ~df["lon"].between(116.0, 123.5)
        mask |= ~df["lat"].between(22.5, 29.0)
    return mask


def month_coverage(df: pd.DataFrame) -> pd.DataFrame:
    return (
        df.groupby("year", dropna=False)
        .agg(n_months=("month", "nunique"), months=("month", lambda s: ",".join(map(str, sorted(pd.Series(s).dropna().astype(int).unique())))))
        .reset_index()
        .sort_values("year")
    )


def df_to_md(df: pd.DataFrame) -> str:
    if df.empty:
        return "_No rows._"
    safe = df.copy()
    safe = safe.fillna("")
    cols = [str(col) for col in safe.columns]
    lines = ["| " + " | ".join(cols) + " |", "| " + " | ".join(["---"] * len(cols)) + " |"]
    for _, row in safe.iterrows():
        vals = [str(row[col]).replace("|", "\\|") for col in safe.columns]
        lines.append("| " + " | ".join(vals) + " |")
    return "\n".join(lines)


def write_qc_report(
    old_raw: pd.DataFrame,
    new_raw: pd.DataFrame,
    merged: pd.DataFrame,
    old_cells: set[str],
    new_cells: set[str],
    col_report: pd.DataFrame,
    invalid_counts: dict[str, int],
    exact_duplicate_count: int,
) -> None:
    out = out_dir()
    missing_new = sorted(old_cells - new_cells)
    missing_old = sorted(new_cells - old_cells)
    cell_counts = merged.groupby(["bay_id", "bay_name"], dropna=False)["cell_id"].nunique().reindex(
        pd.MultiIndex.from_tuples(
            [(bay, merged.loc[merged["bay_id"].eq(bay), "bay_name"].dropna().iloc[0] if not merged.loc[merged["bay_id"].eq(bay), "bay_name"].dropna().empty else "") for bay in BAY_ORDER if bay in set(merged["bay_id"].dropna())],
            names=["bay_id", "bay_name"],
        )
    )
    record_by_year_bay = merged.groupby(["year", "bay_id"], dropna=False).size().unstack(fill_value=0)
    for bay in BAY_ORDER:
        if bay not in record_by_year_bay.columns:
            record_by_year_bay[bay] = 0
    record_by_year_bay = record_by_year_bay[BAY_ORDER].reset_index()

    key_missing = {col: int(merged[col].isna().sum()) for col in KEY_FIELDS if col in merged.columns}
    n_days = merged["n_chl_days"].describe(percentiles=[0.05, 0.25, 0.5, 0.75, 0.95]).to_frame("n_chl_days")

    lines = [
        "# Dataset QC Report, 2003-2024",
        "",
        "## Core Counts",
        "",
        f"- Old raw records, 2003-2019: {len(old_raw):,}",
        f"- New raw records, 2020-2024: {len(new_raw):,}",
        f"- Final merged valid records: {len(merged):,}",
        f"- Year range: {int(merged['year'].min())}-{int(merged['year'].max())}",
        f"- Unique cells in old data: {len(old_cells):,}",
        f"- Unique cells in new data: {len(new_cells):,}",
        f"- Unique cells in merged data: {merged['cell_id'].nunique():,}",
        f"- Exact duplicate rows removed after technical-column removal: {exact_duplicate_count:,}",
        "",
        "## Cell-ID Mismatch",
        "",
        f"- Cells present in old data but missing in new data: {len(missing_new):,}",
        f"- Cells present in new data but missing in old data: {len(missing_old):,}",
        "",
        "Old-only cell IDs:",
        "",
        ", ".join(missing_new) if missing_new else "None",
        "",
        "New-only cell IDs:",
        "",
        ", ".join(missing_old) if missing_old else "None",
        "",
        "## Invalid Raw Values",
        "",
    ]
    lines.extend([f"- {key}: {value:,}" for key, value in invalid_counts.items()])
    lines.extend(
        [
            "",
            "## Missing Values in Key Fields",
            "",
            json.dumps(key_missing, ensure_ascii=False, indent=2),
            "",
            "## Column Compatibility",
            "",
            df_to_md(col_report),
            "",
            "## Cell Counts by Bay",
            "",
            df_to_md(cell_counts.reset_index(name="n_cells")),
            "",
            "## Record Counts by Year and Bay",
            "",
            df_to_md(record_by_year_bay),
            "",
            "## n_chl_days Distribution",
            "",
            df_to_md(n_days.reset_index().rename(columns={"index": "stat"})),
            "",
            "Interpretation note: satellite-derived Chl-a remains a screening-level optical indicator. High values are not treated as direct evidence of pollution, eutrophication, red tide, harmful algal blooms, or causal degradation.",
            "",
        ]
    )
    (out / "reports" / "dataset_qc_report_2003_2024.md").write_text("\n".join(lines), encoding="utf-8")


def main() -> None:
    out = out_dir()
    old_csv = find_old_csv()
    new_csvs = find_new_csvs()
    print(f"[01] Old CSV: {old_csv}")
    print(f"[01] New CSV files: {len(new_csvs)}")

    old_raw = standardize(pd.read_csv(old_csv))
    new_frames = []
    for path in new_csvs:
        frame = standardize(pd.read_csv(path))
        frame["source_file"] = path.name
        new_frames.append(frame)
    new_raw = pd.concat(new_frames, ignore_index=True)
    old_raw["source_file"] = old_csv.name

    old_cols = set(old_raw.columns)
    new_cols = set(new_raw.columns)
    col_report = pd.DataFrame(
        [
            {"column_set": "old_only", "columns": ", ".join(sorted(old_cols - new_cols)) or "None"},
            {"column_set": "new_only", "columns": ", ".join(sorted(new_cols - old_cols)) or "None"},
            {"column_set": "shared", "columns": ", ".join(sorted(old_cols & new_cols))},
        ]
    )
    col_report.to_csv(out / "tables" / "column_compatibility_2003_2024.csv", index=False, encoding="utf-8-sig")

    old_cells = set(old_raw["cell_id"].dropna().astype(str))
    new_cells = set(new_raw["cell_id"].dropna().astype(str))
    mismatch = pd.DataFrame(
        [{"cell_id": cid, "status": "old_only"} for cid in sorted(old_cells - new_cells)]
        + [{"cell_id": cid, "status": "new_only"} for cid in sorted(new_cells - old_cells)]
    )
    mismatch.to_csv(out / "tables" / "cell_id_mismatch_report_2003_2024.csv", index=False, encoding="utf-8-sig")
    mismatch.to_csv(out / "cell_id_mismatch_report_2003_2024.csv", index=False, encoding="utf-8-sig")

    invalid_counts = {
        "old_invalid_rows": int(invalid_mask(old_raw).sum()),
        "new_invalid_rows": int(invalid_mask(new_raw).sum()),
        "non_positive_chla_old": int((pd.to_numeric(old_raw["chl_a_geo_mean"], errors="coerce") <= 0).sum()),
        "non_positive_chla_new": int((pd.to_numeric(new_raw["chl_a_geo_mean"], errors="coerce") <= 0).sum()),
        "negative_n_chl_days_old": int((pd.to_numeric(old_raw["n_chl_days"], errors="coerce") < 0).sum()),
        "negative_n_chl_days_new": int((pd.to_numeric(new_raw["n_chl_days"], errors="coerce") < 0).sum()),
        "impossible_month_old": int((~pd.to_numeric(old_raw["month"], errors="coerce").between(1, 12)).sum()),
        "impossible_month_new": int((~pd.to_numeric(new_raw["month"], errors="coerce").between(1, 12)).sum()),
    }

    shared_columns = [col for col in old_raw.columns if col in new_raw.columns]
    combined = pd.concat([old_raw[shared_columns], new_raw[shared_columns]], ignore_index=True)
    keep = [col for col in combined.columns if col not in DROP_TECHNICAL_COLUMNS]
    combined = combined[keep].copy()
    before_dedup = len(combined)
    combined = combined.drop_duplicates().reset_index(drop=True)
    exact_duplicates = before_dedup - len(combined)
    merged_valid = combined.loc[~invalid_mask(combined)].copy().reset_index(drop=True)
    merged_valid["year"] = merged_valid["year"].astype(int)
    merged_valid["month"] = merged_valid["month"].astype(int)
    merged_valid["log_chla"] = np.log(merged_valid["chl_a_geo_mean"])
    merged_valid = merged_valid.sort_values(["bay_id", "cell_id", "year", "month"]).reset_index(drop=True)

    common_cells = sorted(old_cells & new_cells)
    all_available = merged_valid.copy()
    common = merged_valid.loc[merged_valid["cell_id"].astype(str).isin(common_cells)].copy().reset_index(drop=True)

    all_available.to_csv(out / "data" / "merged_all_available_2003_2024.csv", index=False, encoding="utf-8-sig")
    common.to_csv(out / "data" / "merged_common_cells_2003_2024.csv", index=False, encoding="utf-8-sig")
    merged_valid.to_csv(out / "data" / "fujian_chla_monthly_dataset_2003_2024.csv", index=False, encoding="utf-8-sig")
    merged_valid.to_csv(out / "fujian_chla_monthly_dataset_2003_2024.csv", index=False, encoding="utf-8-sig")

    primary = common if old_cells != new_cells else all_available
    primary_name = "merged_common_cells_2003_2024.csv" if old_cells != new_cells else "merged_all_available_2003_2024.csv"
    primary.to_csv(out / "data" / "primary_analysis_dataset_2003_2024.csv", index=False, encoding="utf-8-sig")
    (out / "data" / "PRIMARY_DATASET.txt").write_text(primary_name + "\n", encoding="utf-8")

    summary_rows = [
        {"metric": "old_raw_records_2003_2019", "value": len(old_raw)},
        {"metric": "new_raw_records_2020_2024", "value": len(new_raw)},
        {"metric": "final_merged_valid_records", "value": len(merged_valid)},
        {"metric": "all_available_records", "value": len(all_available)},
        {"metric": "common_cell_records", "value": len(common)},
        {"metric": "primary_records", "value": len(primary)},
        {"metric": "old_unique_cells", "value": len(old_cells)},
        {"metric": "new_unique_cells", "value": len(new_cells)},
        {"metric": "merged_unique_cells", "value": merged_valid["cell_id"].nunique()},
        {"metric": "common_unique_cells", "value": len(common_cells)},
        {"metric": "old_only_cells", "value": len(old_cells - new_cells)},
        {"metric": "new_only_cells", "value": len(new_cells - old_cells)},
        {"metric": "year_min", "value": int(merged_valid["year"].min())},
        {"metric": "year_max", "value": int(merged_valid["year"].max())},
    ]
    summary = pd.DataFrame(summary_rows)
    summary.to_csv(out / "tables" / "dataset_qc_summary_2003_2024.csv", index=False, encoding="utf-8-sig")
    summary.to_csv(out / "dataset_qc_summary_2003_2024.csv", index=False, encoding="utf-8-sig")

    month_coverage(merged_valid).to_csv(out / "tables" / "month_coverage_by_year_2003_2024.csv", index=False, encoding="utf-8-sig")
    merged_valid.groupby(["bay_id", "bay_name"], dropna=False)["cell_id"].nunique().reset_index(name="n_cells").to_csv(
        out / "tables" / "cell_counts_by_bay_2003_2024.csv", index=False, encoding="utf-8-sig"
    )
    merged_valid.groupby(["year", "bay_id"], dropna=False).size().reset_index(name="n_records").to_csv(
        out / "tables" / "record_counts_by_year_bay_2003_2024.csv", index=False, encoding="utf-8-sig"
    )

    write_qc_report(old_raw, new_raw, merged_valid, old_cells, new_cells, col_report, invalid_counts, exact_duplicates)
    print(f"[01] Old cells: {len(old_cells)}; new cells: {len(new_cells)}; common cells: {len(common_cells)}")
    print(f"[01] Old-only cells: {len(old_cells-new_cells)}; new-only cells: {len(new_cells-old_cells)}")
    print(f"[01] Final merged valid records: {len(merged_valid)}")
    print(f"[01] Primary dataset: {primary_name} ({len(primary)} records)")


if __name__ == "__main__":
    main()
