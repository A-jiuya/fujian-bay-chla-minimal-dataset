from __future__ import annotations

import json
from pathlib import Path

import geopandas as gpd
import numpy as np
import pandas as pd
from scipy.stats import spearmanr
from shapely.geometry import Point
from sklearn.cluster import KMeans
from sklearn.impute import SimpleImputer
from sklearn.metrics import silhouette_score
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler


BAY_ORDER = ["DSB", "XMB", "QZB", "MZB", "XHB", "LYB", "SSB"]
RANDOM_SEED = 42
P90_DEFS = {
    "cell_month": {"label": "cell-month P90", "group": ["cell_id", "month"], "min_n": 5},
    "bay_month": {"label": "bay-month P90", "group": ["bay_id", "month"], "min_n": 20},
    "regional_month": {"label": "regional-month P90", "group": ["month"], "min_n": 80},
}
REGIME_COLORS = {"C0": "#4E79A7", "C1": "#59A14F", "C2": "#F28E2B", "C3": "#E15759"}
REGIME_NAMES = {
    "C0": "intermediate seasonal pattern",
    "C1": "weak-amplitude / relatively stable pattern",
    "C2": "high-amplitude winter or early-year enhanced pattern",
    "C3": "recurrent high-anomaly pattern",
}


def root_dir() -> Path:
    return Path(__file__).resolve().parent


def out_dir() -> Path:
    out = root_dir() / "output_2003_2024_topjournal"
    for sub in ["data", "tables", "reports", "figures", "gis", "models"]:
        (out / sub).mkdir(parents=True, exist_ok=True)
    return out


def minmax(s: pd.Series) -> pd.Series:
    vals = pd.to_numeric(s, errors="coerce")
    lo = vals.min(skipna=True)
    hi = vals.max(skipna=True)
    if pd.isna(lo) or pd.isna(hi) or hi == lo:
        return pd.Series(0.0, index=s.index)
    return (vals - lo) / (hi - lo)


def load_dataset(kind: str = "primary") -> pd.DataFrame:
    data_dir = out_dir() / "data"
    if kind == "primary":
        path = data_dir / "primary_analysis_dataset_2003_2024.csv"
    elif kind == "all":
        path = data_dir / "merged_all_available_2003_2024.csv"
    elif kind == "common":
        path = data_dir / "merged_common_cells_2003_2024.csv"
    else:
        raise ValueError(kind)
    df = pd.read_csv(path)
    df["date"] = pd.to_datetime(df["date"], errors="coerce")
    df["year"] = pd.to_numeric(df["year"], errors="coerce").astype(int)
    df["month"] = pd.to_numeric(df["month"], errors="coerce").astype(int)
    df["chl_a_geo_mean"] = pd.to_numeric(df["chl_a_geo_mean"], errors="coerce")
    if "log_chla" not in df:
        df["log_chla"] = np.log(df["chl_a_geo_mean"])
    return df.sort_values(["bay_id", "cell_id", "year", "month"]).reset_index(drop=True)


def p90_thresholds_and_labels(df: pd.DataFrame, suffix: str = "") -> tuple[dict[str, pd.DataFrame], pd.DataFrame]:
    work = df.copy()
    thresholds = {}
    for name, spec in P90_DEFS.items():
        p = (
            work.groupby(spec["group"], dropna=False)["log_chla"]
            .agg(threshold_n="count", p90_log_chla=lambda s: s.quantile(0.90))
            .reset_index()
        )
        p["p90_chl_a_geo_mean"] = np.exp(p["p90_log_chla"])
        p["threshold_ok"] = p["threshold_n"] >= spec["min_n"]
        thresholds[name] = p
        p.to_csv(out_dir() / "tables" / f"p90_thresholds_{name}_2003_2024{suffix}.csv", index=False, encoding="utf-8-sig")
        if suffix == "":
            p.to_csv(out_dir() / f"p90_thresholds_{name}_2003_2024.csv", index=False, encoding="utf-8-sig")
        work = work.merge(p, on=spec["group"], how="left", validate="many_to_one", suffixes=("", f"_{name}"))
        work[f"{name}_p90_log_chla"] = work["p90_log_chla"]
        work[f"{name}_threshold_n"] = work["threshold_n"]
        work[f"{name}_threshold_ok"] = work["threshold_ok"]
        work[f"high_anomaly_{name}"] = np.where(work[f"{name}_threshold_ok"], (work["log_chla"] > work[f"{name}_p90_log_chla"]).astype(int), np.nan)
        work = work.drop(columns=["threshold_n", "p90_log_chla", "p90_chl_a_geo_mean", "threshold_ok"])
    work["high_anomaly_baymonth"] = work["high_anomaly_bay_month"]
    keep = [
        "cell_id",
        "bay_id",
        "bay_name",
        "bay_name_cn",
        "lon",
        "lat",
        "year",
        "month",
        "date",
        "chl_a_geo_mean",
        "log_chla",
        "n_chl_days",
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
        "high_anomaly_cell_month",
        "high_anomaly_bay_month",
        "high_anomaly_regional_month",
        "high_anomaly_baymonth",
        "cell_month_threshold_n",
        "bay_month_threshold_n",
        "regional_month_threshold_n",
    ]
    labels = work[[col for col in keep if col in work.columns]].copy()
    labels.to_csv(out_dir() / "tables" / f"chla_anomaly_labels_2003_2024{suffix}.csv", index=False, encoding="utf-8-sig")
    if suffix == "":
        labels.to_csv(out_dir() / "chla_anomaly_labels_2003_2024.csv", index=False, encoding="utf-8-sig")
    return thresholds, labels


def monthly_climatology(labels: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    bay = (
        labels.groupby(["bay_id", "bay_name", "month"], dropna=False)["chl_a_geo_mean"]
        .agg(n_obs="count", median_chla="median", mean_chla="mean", q25_chla=lambda s: s.quantile(0.25), q75_chla=lambda s: s.quantile(0.75))
        .reset_index()
    )
    bay["iqr_chla"] = bay["q75_chla"] - bay["q25_chla"]
    bay.to_csv(out_dir() / "tables" / "bay_monthly_chla_climatology_2003_2024.csv", index=False, encoding="utf-8-sig")
    cell = (
        labels.groupby(["cell_id", "bay_id", "bay_name", "lon", "lat", "month"], dropna=False)["chl_a_geo_mean"]
        .agg(n_obs="count", median_chla="median", mean_chla="mean", q25_chla=lambda s: s.quantile(0.25), q75_chla=lambda s: s.quantile(0.75))
        .reset_index()
    )
    cell.to_csv(out_dir() / "tables" / "cell_monthly_chla_climatology_2003_2024.csv", index=False, encoding="utf-8-sig")
    return bay, cell


def phenology_metrics(labels: pd.DataFrame, cell_clim: pd.DataFrame) -> pd.DataFrame:
    rows = []
    grouped = labels.groupby("cell_id", sort=True)
    for cell_id, sub in grouped:
        clim = cell_clim.loc[cell_clim["cell_id"].eq(cell_id)].sort_values("month")
        monthly = clim.set_index("month")["median_chla"]
        peak_month = int(monthly.idxmax()) if len(monthly) else np.nan
        angle = 2 * np.pi * (peak_month - 1) / 12 if pd.notna(peak_month) else np.nan
        chla = pd.to_numeric(sub["chl_a_geo_mean"], errors="coerce")
        first = sub.iloc[0]
        annual = sub.groupby("year")["log_chla"].median().dropna()
        slope = np.nan
        if len(annual) >= 3:
            x = annual.index.to_numpy(dtype=float)
            y = annual.to_numpy(dtype=float)
            slope = float(np.polyfit(x, y, 1)[0])
        rows.append(
            {
                "cell_id": cell_id,
                "bay_id": first["bay_id"],
                "bay_name": first["bay_name"],
                "bay_name_cn": first.get("bay_name_cn", np.nan),
                "lon": float(first["lon"]),
                "lat": float(first["lat"]),
                "n_obs": int(len(sub)),
                "n_years": int(sub["year"].nunique()),
                "n_months_observed": int(sub["month"].nunique()),
                "long_term_chla_geo_mean": float(np.exp(sub["log_chla"].mean())),
                "long_term_chla_median": float(chla.median()),
                "seasonal_amplitude": float(monthly.max() - monthly.min()) if len(monthly) else np.nan,
                "seasonal_amplitude_log_chla": float(np.log(monthly.max()) - np.log(monthly.min())) if len(monthly) and monthly.min() > 0 else np.nan,
                "cv": float(chla.std(ddof=1) / chla.mean()) if chla.mean() > 0 else np.nan,
                "coefficient_of_variation": float(chla.std(ddof=1) / chla.mean()) if chla.mean() > 0 else np.nan,
                "peak_month": peak_month,
                "circular_peak_time": float(angle) if pd.notna(angle) else np.nan,
                "peak_month_sin": float(np.sin(angle)) if pd.notna(angle) else np.nan,
                "peak_month_cos": float(np.cos(angle)) if pd.notna(angle) else np.nan,
                "hafreq": float(pd.to_numeric(sub["high_anomaly_baymonth"], errors="coerce").mean(skipna=True)),
                "high_anomaly_frequency": float(pd.to_numeric(sub["high_anomaly_baymonth"], errors="coerce").mean(skipna=True)),
                "n_high_anomaly_baymonth": int(pd.to_numeric(sub["high_anomaly_baymonth"], errors="coerce").sum(skipna=True)),
                "trend_slope_annual_log_chla": slope,
                "dist_to_mouth_km": float(pd.to_numeric(sub["dist_to_mouth_km"], errors="coerce").median()),
                "bay_area_km2": float(pd.to_numeric(sub["bay_area_km2"], errors="coerce").median()),
                "water_fraction_2km": float(pd.to_numeric(sub["water_fraction_2km"], errors="coerce").median()),
                "built_share_pct_2000_10km": float(pd.to_numeric(sub["built_share_pct_2000_10km"], errors="coerce").median()),
                "built_share_pct_2015_10km": float(pd.to_numeric(sub["built_share_pct_2015_10km"], errors="coerce").median()),
                "built_growth_pp_2000_2015_10km": float(pd.to_numeric(sub["built_growth_pp_2000_2015_10km"], errors="coerce").median()),
            }
        )
    metrics = pd.DataFrame(rows)
    metrics.to_csv(out_dir() / "tables" / "phenology_metrics_2003_2024.csv", index=False, encoding="utf-8-sig")
    metrics.to_csv(out_dir() / "phenology_metrics_2003_2024.csv", index=False, encoding="utf-8-sig")
    return metrics


def relabel_clusters(metrics: pd.DataFrame, raw_col: str = "cluster_raw") -> pd.DataFrame:
    out = metrics.copy()
    summary = (
        out.groupby(raw_col)
        .agg(
            n_cells=("cell_id", "count"),
            med_amp=("seasonal_amplitude_log_chla", "median"),
            med_cv=("cv", "median"),
            med_hafreq=("hafreq", "median"),
            med_peak=("peak_month", "median"),
            med_level=("long_term_chla_geo_mean", "median"),
        )
        .reset_index()
    )
    remaining = set(summary[raw_col].tolist())
    mapping = {}
    c3 = summary.sort_values(["med_hafreq", "med_level"], ascending=False).iloc[0][raw_col]
    mapping[c3] = "C3"
    remaining.remove(c3)
    c1 = summary.loc[summary[raw_col].isin(remaining)].assign(stable_score=lambda d: minmax(d["med_amp"]) + minmax(d["med_cv"])).sort_values("stable_score").iloc[0][raw_col]
    mapping[c1] = "C1"
    remaining.remove(c1)
    rem = summary.loc[summary[raw_col].isin(remaining)].copy()
    rem["early_peak"] = rem["med_peak"].isin([12, 1, 2, 3, 4]).astype(int)
    c2 = rem.sort_values(["early_peak", "med_amp"], ascending=False).iloc[0][raw_col]
    mapping[c2] = "C2"
    remaining.remove(c2)
    for raw in remaining:
        mapping[raw] = "C0"
    out["regime"] = out[raw_col].map(mapping)
    out["reg_nm"] = out["regime"].map(REGIME_NAMES)
    summary["regime"] = summary[raw_col].map(mapping)
    summary["reg_nm"] = summary["regime"].map(REGIME_NAMES)
    return out, summary.sort_values("regime")


def cluster_phenology(metrics: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    features = ["long_term_chla_geo_mean", "seasonal_amplitude_log_chla", "cv", "peak_month_sin", "peak_month_cos", "hafreq"]
    work = metrics.copy()
    X = work[features].replace([np.inf, -np.inf], np.nan)
    X["long_term_chla_geo_mean"] = np.log(X["long_term_chla_geo_mean"])
    pipe = Pipeline([("imputer", SimpleImputer(strategy="median")), ("scaler", StandardScaler())])
    Xs = pipe.fit_transform(X)
    eval_rows = []
    labels_by_k = {}
    for k in range(2, 7):
        model = KMeans(n_clusters=k, n_init=80, random_state=RANDOM_SEED)
        labels = model.fit_predict(Xs)
        labels_by_k[k] = labels
        counts = pd.Series(labels).value_counts().sort_index()
        eval_rows.append(
            {
                "method": "KMeans",
                "k": k,
                "silhouette": float(silhouette_score(Xs, labels)),
                "min_cluster_size": int(counts.min()),
                "max_cluster_size": int(counts.max()),
                "cluster_sizes": json.dumps({int(i): int(v) for i, v in counts.items()}),
            }
        )
    eval_df = pd.DataFrame(eval_rows)
    eval_df["selected_for_manuscript"] = eval_df["k"].eq(4)
    work["cluster_raw"] = labels_by_k[4]
    regimes, regime_summary = relabel_clusters(work)
    regimes["cluster_method"] = "KMeans"
    regimes["cluster_k"] = 4
    regimes["cluster_silhouette_k4"] = float(eval_df.loc[eval_df["k"].eq(4), "silhouette"].iloc[0])
    regimes["conf"] = np.where(regimes["n_obs"] >= 180, "high", np.where(regimes["n_obs"] >= 120, "moderate", "low"))
    regimes.to_csv(out_dir() / "tables" / "cell_phenology_regimes_2003_2024.csv", index=False, encoding="utf-8-sig")
    regimes.to_csv(out_dir() / "cell_phenology_regimes_2003_2024.csv", index=False, encoding="utf-8-sig")
    eval_df.to_csv(out_dir() / "tables" / "cluster_evaluation_2003_2024.csv", index=False, encoding="utf-8-sig")
    eval_df.to_csv(out_dir() / "cluster_evaluation_2003_2024.csv", index=False, encoding="utf-8-sig")
    regime_summary.to_csv(out_dir() / "tables" / "cluster_summary_2003_2024.csv", index=False, encoding="utf-8-sig")
    return regimes, eval_df, regime_summary


def priority_classes(regimes: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    out = regimes.copy()
    bay_counts = out.groupby("bay_id")["cell_id"].nunique()
    out["bay_cell_count"] = out["bay_id"].map(bay_counts)
    out["data_conf"] = np.select(
        [out["n_obs"] >= 180, out["n_obs"] >= 120],
        [1.0, 0.7],
        default=0.0,
    )
    out["low_conf"] = ((out["data_conf"] <= 0.0) | (out["bay_cell_count"] < 3)).astype(int)
    out["freq_component"] = minmax(out["hafreq"])
    out["amp_component"] = minmax(out["seasonal_amplitude_log_chla"])
    out["cv_component"] = minmax(out["cv"])
    out["prio_scr"] = 0.50 * out["freq_component"] + 0.30 * out["amp_component"] + 0.20 * out["cv_component"]
    out["prio_cls"] = np.select(
        [
            out["low_conf"].eq(1),
            (out["hafreq"] >= out["hafreq"].quantile(0.75)) | (out["prio_scr"] >= 0.55),
            (out["hafreq"] >= out["hafreq"].quantile(0.40)) | (out["prio_scr"] >= 0.35),
        ],
        ["Low-confidence", "High priority", "Moderate priority"],
        default="Low priority",
    )
    out["prio_rnk"] = out["prio_cls"].map({"Low-confidence": 0, "Low priority": 1, "Moderate priority": 2, "High priority": 3}).astype(int)
    out = out.rename(columns={"long_term_chla_geo_mean": "lt_chla", "seasonal_amplitude": "amp", "peak_month": "peak_m"})
    keep_cols = [
        "cell_id",
        "bay_id",
        "bay_name",
        "bay_name_cn",
        "lon",
        "lat",
        "regime",
        "reg_nm",
        "amp",
        "seasonal_amplitude_log_chla",
        "cv",
        "peak_m",
        "circular_peak_time",
        "hafreq",
        "n_obs",
        "conf",
        "data_conf",
        "low_conf",
        "prio_cls",
        "prio_rnk",
        "prio_scr",
        "freq_component",
        "amp_component",
        "cv_component",
        "bay_cell_count",
    ]
    priority = out[[col for col in keep_cols if col in out.columns]].copy()
    priority.to_csv(out_dir() / "tables" / "monitoring_priority_cells_2003_2024.csv", index=False, encoding="utf-8-sig")
    priority.to_csv(out_dir() / "monitoring_priority_cells_2003_2024.csv", index=False, encoding="utf-8-sig")
    by_bay = (
        priority.groupby(["bay_id", "prio_cls"], dropna=False)
        .agg(n_cells=("cell_id", "nunique"), median_priority_score=("prio_scr", "median"), median_hafreq=("hafreq", "median"))
        .reset_index()
    )
    by_bay.to_csv(out_dir() / "tables" / "monitoring_priority_by_bay_2003_2024.csv", index=False, encoding="utf-8-sig")
    by_bay.to_csv(out_dir() / "monitoring_priority_by_bay_2003_2024.csv", index=False, encoding="utf-8-sig")
    return priority, by_bay


def save_geojsons(regimes: pd.DataFrame, priority: pd.DataFrame) -> None:
    gdf_reg = gpd.GeoDataFrame(regimes.copy(), geometry=[Point(xy) for xy in zip(regimes["lon"], regimes["lat"])], crs="EPSG:4326")
    gdf_reg.to_file(out_dir() / "gis" / "cell_phenology_regimes_2003_2024.geojson", driver="GeoJSON")
    gdf_reg.to_file(out_dir() / "cell_phenology_regimes_2003_2024.geojson", driver="GeoJSON")
    gdf_pri = gpd.GeoDataFrame(priority.copy(), geometry=[Point(xy) for xy in zip(priority["lon"], priority["lat"])], crs="EPSG:4326")
    gdf_pri.to_file(out_dir() / "gis" / "monitoring_priority_cells_2003_2024.geojson", driver="GeoJSON")
    gdf_pri.to_file(out_dir() / "monitoring_priority_cells_2003_2024.geojson", driver="GeoJSON")


def sensitivity_check(primary_labels: pd.DataFrame) -> pd.DataFrame:
    all_df = load_dataset("all")
    _, all_labels = p90_thresholds_and_labels(all_df, suffix="_all_available_sensitivity")
    primary_bay = (
        primary_labels.groupby("bay_id")
        .agg(median_chla_primary=("chl_a_geo_mean", "median"), hafreq_primary=("high_anomaly_baymonth", "mean"), n_cells_primary=("cell_id", "nunique"))
        .reset_index()
    )
    all_bay = (
        all_labels.groupby("bay_id")
        .agg(median_chla_all=("chl_a_geo_mean", "median"), hafreq_all=("high_anomaly_baymonth", "mean"), n_cells_all=("cell_id", "nunique"))
        .reset_index()
    )
    comp = primary_bay.merge(all_bay, on="bay_id", how="outer")
    comp["median_chla_diff_all_minus_primary"] = comp["median_chla_all"] - comp["median_chla_primary"]
    comp["hafreq_diff_all_minus_primary"] = comp["hafreq_all"] - comp["hafreq_primary"]
    if comp[["median_chla_primary", "median_chla_all"]].dropna().shape[0] >= 3:
        comp.attrs["spearman_median_chla"] = spearmanr(comp["median_chla_primary"], comp["median_chla_all"], nan_policy="omit").statistic
    if comp[["hafreq_primary", "hafreq_all"]].dropna().shape[0] >= 3:
        comp.attrs["spearman_hafreq"] = spearmanr(comp["hafreq_primary"], comp["hafreq_all"], nan_policy="omit").statistic
    comp.to_csv(out_dir() / "tables" / "sensitivity_all_available_vs_common_2003_2024.csv", index=False, encoding="utf-8-sig")
    return comp


def write_report(labels: pd.DataFrame, regimes: pd.DataFrame, eval_df: pd.DataFrame, priority: pd.DataFrame, sensitivity: pd.DataFrame) -> None:
    counts = regimes["regime"].value_counts().sort_index()
    pr_counts = priority["prio_cls"].value_counts()
    lines = [
        "# Phenology, Anomaly, and Monitoring-Priority Report, 2003-2024",
        "",
        f"- Primary records: {len(labels):,}",
        f"- Primary sampling cells: {labels['cell_id'].nunique():,}",
        f"- Bay-month P90 high-anomaly records: {int(labels['high_anomaly_baymonth'].sum(skipna=True)):,}",
        f"- Bay-month P90 high-anomaly frequency: {labels['high_anomaly_baymonth'].mean(skipna=True):.3f}",
        "",
        "## Cluster Evaluation",
        "",
        eval_df.to_string(index=False),
        "",
        "## Final Four-Regime Counts",
        "",
        counts.to_string(),
        "",
        "## Monitoring-Priority Counts",
        "",
        pr_counts.to_string(),
        "",
        "## Common-Cell vs All-Available Sensitivity",
        "",
        sensitivity.to_string(index=False),
        "",
        "Interpretation note: high Chl-a anomalies are statistical satellite-derived optical signals and are not interpreted as direct evidence of nutrients, pollution, eutrophication, red tides, harmful algal blooms, or causal ecosystem degradation.",
        "",
    ]
    (out_dir() / "reports" / "phenology_anomaly_priority_report_2003_2024.md").write_text("\n".join(lines), encoding="utf-8")


def main() -> None:
    print("[02] Loading primary dataset")
    df = load_dataset("primary")
    print(f"[02] Rows: {len(df):,}; cells: {df['cell_id'].nunique():,}")
    _, labels = p90_thresholds_and_labels(df)
    bay_clim, cell_clim = monthly_climatology(labels)
    metrics = phenology_metrics(labels, cell_clim)
    regimes, eval_df, regime_summary = cluster_phenology(metrics)
    priority, by_bay = priority_classes(regimes)
    save_geojsons(regimes, priority)
    sensitivity = sensitivity_check(labels)
    write_report(labels, regimes, eval_df, priority, sensitivity)
    print("[02] Saved anomaly labels, phenology regimes, monitoring priority classes, and sensitivity outputs")


if __name__ == "__main__":
    main()
