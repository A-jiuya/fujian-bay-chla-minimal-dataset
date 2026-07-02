from __future__ import annotations

from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd


BAY_ORDER = ["DSB", "XMB", "QZB", "MZB", "XHB", "LYB", "SSB"]
BAY_COLORS = {
    "DSB": "#4E79A7",
    "XMB": "#59A14F",
    "QZB": "#F28E2B",
    "MZB": "#E15759",
    "XHB": "#76B7B2",
    "LYB": "#B07AA1",
    "SSB": "#9C755F",
}
REGIME_COLORS = {"C0": "#4E79A7", "C1": "#59A14F", "C2": "#F28E2B", "C3": "#E15759"}
PRIORITY_COLORS = {
    "High priority": "#D55E00",
    "Moderate priority": "#E69F00",
    "Low priority": "#56B4E9",
    "Low-confidence": "#BDBDBD",
}
PRIORITY_ORDER = ["High priority", "Moderate priority", "Low priority", "Low-confidence"]


def root_dir() -> Path:
    return Path(__file__).resolve().parent


def out_dir() -> Path:
    out = root_dir() / "output_2003_2024_topjournal"
    for sub in ["figures", "tables", "reports", "gis"]:
        (out / sub).mkdir(parents=True, exist_ok=True)
    return out


def setup_style() -> None:
    plt.rcParams.update(
        {
            "font.family": "DejaVu Sans",
            "font.size": 8.5,
            "axes.titlesize": 10,
            "axes.labelsize": 8.5,
            "xtick.labelsize": 7.5,
            "ytick.labelsize": 7.5,
            "legend.fontsize": 7.5,
            "axes.linewidth": 0.8,
            "axes.spines.top": False,
            "axes.spines.right": False,
            "figure.facecolor": "white",
            "axes.facecolor": "white",
            "savefig.facecolor": "white",
            "pdf.fonttype": 42,
            "ps.fonttype": 42,
        }
    )


def save_fig(fig: plt.Figure, name: str) -> None:
    base = out_dir() / "figures" / name
    fig.savefig(base.with_suffix(".png"), dpi=600, bbox_inches="tight")
    fig.savefig(base.with_suffix(".pdf"), bbox_inches="tight")
    fig.savefig(base.with_suffix(".svg"), bbox_inches="tight")
    plt.close(fig)


def panel_label(ax: plt.Axes, label: str) -> None:
    ax.text(
        -0.10,
        1.00,
        label,
        transform=ax.transAxes,
        fontsize=11,
        fontweight="bold",
        va="top",
        ha="left",
        bbox={"facecolor": "white", "edgecolor": "none", "pad": 0.3, "alpha": 0.85},
    )


def light_grid(ax: plt.Axes, axis: str = "y") -> None:
    ax.grid(axis=axis, color="#E6E6E6", linewidth=0.6)
    ax.tick_params(length=3, width=0.7)


def load_csv(name: str) -> pd.DataFrame:
    return pd.read_csv(out_dir() / "tables" / name)


def old_raw_path() -> Path:
    candidates = [
        root_dir() / "data" / "raw" / "fujian_chla_monthly_dataset_2003_2019.csv",
        root_dir() / "gee数据集" / "fujian_chla_monthly_dataset_2003_2019.csv",
    ]
    for path in candidates:
        if path.exists():
            return path
    raise FileNotFoundError("Could not locate the 2003-2019 raw monthly dataset.")


def new_raw_paths() -> list[Path]:
    candidates = sorted((out_dir() / "input_new_gee").glob("fujian_chla_monthly_dataset_20*.csv"))
    paths = [p for p in candidates if p.stem[-4:].isdigit() and 2020 <= int(p.stem[-4:]) <= 2024]
    if len(paths) != 5:
        raise FileNotFoundError("Could not locate exactly five 2020-2024 annual GEE CSV exports.")
    return paths


def load_raw_parts() -> tuple[pd.DataFrame, pd.DataFrame]:
    old = pd.read_csv(old_raw_path())
    new_frames = []
    for path in new_raw_paths():
        frame = pd.read_csv(path)
        frame["source_file"] = path.name
        new_frames.append(frame)
    return old, pd.concat(new_frames, ignore_index=True)


def common_cell_qc_figure() -> pd.DataFrame:
    old, new = load_raw_parts()
    old_cells = set(old["cell_id"].dropna().astype(str))
    new_cells = set(new["cell_id"].dropna().astype(str))
    common = sorted(old_cells & new_cells)
    old_only = sorted(old_cells - new_cells)
    new_only = sorted(new_cells - old_cells)

    old_meta = old.drop_duplicates("cell_id")[["cell_id", "bay_id", "bay_name", "lon", "lat"]].copy()
    new_meta = new.drop_duplicates("cell_id")[["cell_id", "bay_id", "bay_name", "lon", "lat"]].copy()
    meta = pd.concat([old_meta, new_meta], ignore_index=True).drop_duplicates("cell_id")
    meta["status"] = np.select(
        [meta["cell_id"].astype(str).isin(old_only), meta["cell_id"].astype(str).isin(new_only), meta["cell_id"].astype(str).isin(common)],
        ["old_only_missing_2020_2024", "new_only", "common_cell"],
        default="other",
    )
    meta = meta.loc[meta["status"].ne("other")].sort_values(["status", "bay_id", "cell_id"])
    meta.to_csv(out_dir() / "tables" / "common_cell_qc_spatial_2003_2024.csv", index=False, encoding="utf-8-sig")

    old["period"] = "2003-2019"
    new["period"] = "2020-2024"
    raw = pd.concat([old, new], ignore_index=True, sort=False)
    raw["year"] = pd.to_numeric(raw["year"], errors="coerce").astype("Int64")
    raw["n_chl_days"] = pd.to_numeric(raw["n_chl_days"], errors="coerce")
    year_bay = raw.groupby(["year", "bay_id"]).size().unstack(fill_value=0)
    for bay in BAY_ORDER:
        if bay not in year_bay.columns:
            year_bay[bay] = 0
    year_bay = year_bay[BAY_ORDER]
    year_bay.to_csv(out_dir() / "tables" / "raw_record_count_by_year_bay_2003_2024.csv", encoding="utf-8-sig")

    fig = plt.figure(figsize=(11.4, 7.2))
    gs = fig.add_gridspec(2, 2, height_ratios=[0.95, 1.05], wspace=0.32, hspace=0.34)

    ax = fig.add_subplot(gs[0, 0])
    counts = pd.Series({"Old only": len(old_only), "Common": len(common), "New only": len(new_only)})
    ax.bar(counts.index, counts.values, color=["#D55E00", "#4E79A7", "#999999"], edgecolor="white")
    for i, value in enumerate(counts.values):
        ax.text(i, value + max(counts.values) * 0.02, str(int(value)), ha="center", va="bottom", fontsize=9)
    ax.set_ylabel("Sampling cells")
    ax.set_title("Cell-set consistency")
    panel_label(ax, "(a)")
    light_grid(ax)

    ax = fig.add_subplot(gs[0, 1])
    common_meta = meta.loc[meta["status"].eq("common_cell")]
    ax.scatter(common_meta["lon"], common_meta["lat"], s=18, color="#B8C4CC", edgecolor="white", linewidth=0.2, label="Common cells")
    missing_meta = meta.loc[meta["status"].eq("old_only_missing_2020_2024")]
    if not missing_meta.empty:
        ax.scatter(missing_meta["lon"], missing_meta["lat"], s=64, color="#D55E00", marker="X", edgecolor="white", linewidth=0.5, label="Old-only cells")
    ax.set_xlabel("Longitude")
    ax.set_ylabel("Latitude")
    ax.set_title("Spatial location of retained and missing cells")
    ax.set_aspect("equal", adjustable="box")
    ax.legend(frameon=False, loc="lower right")
    panel_label(ax, "(b)")
    light_grid(ax, axis="both")

    ax = fig.add_subplot(gs[1, 0])
    im = ax.imshow(year_bay.T, aspect="auto", cmap="viridis", origin="lower")
    ax.set_yticks(np.arange(len(BAY_ORDER)))
    ax.set_yticklabels(BAY_ORDER)
    ax.set_xticks(np.arange(len(year_bay.index)))
    ax.set_xticklabels(year_bay.index.astype(int), rotation=90)
    ax.set_xlabel("Year")
    ax.set_title("Raw record coverage by year and bay")
    panel_label(ax, "(c)")
    cb = fig.colorbar(im, ax=ax, shrink=0.78)
    cb.set_label("Records")

    ax = fig.add_subplot(gs[1, 1])
    bins = np.arange(0, np.nanmax(raw["n_chl_days"]) + 2) - 0.5
    for period, color in [("2003-2019", "#4E79A7"), ("2020-2024", "#E69F00")]:
        vals = raw.loc[raw["period"].eq(period), "n_chl_days"].dropna()
        ax.hist(vals, bins=bins, density=True, alpha=0.55, color=color, edgecolor="white", label=period)
    ax.set_xlabel("n_chl_days")
    ax.set_ylabel("Density")
    ax.set_title("Observation-day support before and after extension")
    ax.legend(frameon=False)
    panel_label(ax, "(d)")
    light_grid(ax)

    save_fig(fig, "fig0_common_cell_qc_2003_2024_topjournal")
    return meta


def period_change_figure(labels: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    work = labels.copy()
    work["period"] = np.where(work["year"] <= 2019, "2003-2019", "2020-2024")
    work = work.loc[work["period"].isin(["2003-2019", "2020-2024"])].copy()

    bay_month = (
        work.groupby(["bay_id", "period", "month"], dropna=False)
        .agg(median_chla=("chl_a_geo_mean", "median"), median_log_chla=("log_chla", "median"), hafreq=("high_anomaly_baymonth", "mean"), n_records=("cell_id", "size"))
        .reset_index()
    )
    pivot = bay_month.pivot_table(index=["bay_id", "month"], columns="period", values="median_chla").reset_index()
    pivot["delta_median_chla_2020_2024_minus_2003_2019"] = pivot["2020-2024"] - pivot["2003-2019"]
    pivot.to_csv(out_dir() / "tables" / "bay_month_period_change_2003_2024.csv", index=False, encoding="utf-8-sig")

    cell_period = (
        work.groupby(["cell_id", "bay_id", "bay_name", "lon", "lat", "period"], dropna=False)
        .agg(median_chla=("chl_a_geo_mean", "median"), median_log_chla=("log_chla", "median"), hafreq=("high_anomaly_baymonth", "mean"), n_records=("cell_id", "size"))
        .reset_index()
    )
    cell = cell_period.pivot_table(index=["cell_id", "bay_id", "bay_name", "lon", "lat"], columns="period", values=["median_chla", "median_log_chla", "hafreq", "n_records"])
    cell.columns = [f"{a}_{b.replace('-', '_')}" for a, b in cell.columns]
    cell = cell.reset_index()
    cell["delta_log_median_chla_recent_minus_historical"] = cell["median_log_chla_2020_2024"] - cell["median_log_chla_2003_2019"]
    cell["delta_hafreq_recent_minus_historical"] = cell["hafreq_2020_2024"] - cell["hafreq_2003_2019"]
    cell.to_csv(out_dir() / "tables" / "cell_period_change_2003_2024.csv", index=False, encoding="utf-8-sig")

    bay_summary = (
        work.groupby(["bay_id", "period"], dropna=False)
        .agg(median_chla=("chl_a_geo_mean", "median"), median_log_chla=("log_chla", "median"), hafreq=("high_anomaly_baymonth", "mean"), n_records=("cell_id", "size"), n_cells=("cell_id", "nunique"))
        .reset_index()
        .pivot_table(index="bay_id", columns="period", values=["median_chla", "median_log_chla", "hafreq", "n_records", "n_cells"])
    )
    bay_summary.columns = [f"{a}_{b.replace('-', '_')}" for a, b in bay_summary.columns]
    bay_summary = bay_summary.reset_index()
    bay_summary["delta_median_chla_recent_minus_historical"] = bay_summary["median_chla_2020_2024"] - bay_summary["median_chla_2003_2019"]
    bay_summary["delta_hafreq_recent_minus_historical"] = bay_summary["hafreq_2020_2024"] - bay_summary["hafreq_2003_2019"]
    bay_summary.to_csv(out_dir() / "tables" / "bay_period_summary_2003_2024.csv", index=False, encoding="utf-8-sig")

    fig = plt.figure(figsize=(11.8, 7.2))
    gs = fig.add_gridspec(2, 2, wspace=0.33, hspace=0.36)

    ax = fig.add_subplot(gs[0, 0])
    heat = pivot.pivot(index="bay_id", columns="month", values="delta_median_chla_2020_2024_minus_2003_2019").reindex(BAY_ORDER)
    vmax = float(np.nanmax(np.abs(heat.to_numpy()))) if np.isfinite(heat.to_numpy()).any() else 1.0
    im = ax.imshow(heat, aspect="auto", cmap="RdBu_r", vmin=-vmax, vmax=vmax)
    ax.set_yticks(np.arange(len(heat.index)))
    ax.set_yticklabels(heat.index)
    ax.set_xticks(np.arange(12))
    ax.set_xticklabels(np.arange(1, 13))
    ax.set_xlabel("Month")
    ax.set_title("Recent-minus-historical bay-month Chl-a")
    panel_label(ax, "(a)")
    cb = fig.colorbar(im, ax=ax, shrink=0.80)
    cb.set_label("Delta median Chl-a (mg m$^{-3}$)")

    ax = fig.add_subplot(gs[0, 1])
    for bay in BAY_ORDER:
        sub = cell.loc[cell["bay_id"].eq(bay)]
        if not sub.empty:
            ax.scatter(
                sub["delta_log_median_chla_recent_minus_historical"],
                sub["delta_hafreq_recent_minus_historical"],
                s=22,
                alpha=0.78,
                color=BAY_COLORS[bay],
                edgecolor="white",
                linewidth=0.25,
                label=bay,
            )
    ax.axhline(0, color="#555555", linewidth=0.8, linestyle="--")
    ax.axvline(0, color="#555555", linewidth=0.8, linestyle="--")
    ax.set_xlabel("Delta median log Chl-a")
    ax.set_ylabel("Delta high-anomaly frequency")
    ax.set_title("Cell-level extension-period contrast")
    ax.legend(frameon=False, ncol=2, loc="best")
    panel_label(ax, "(b)")
    light_grid(ax, axis="both")

    ax = fig.add_subplot(gs[1, 0])
    bay_bar = bay_summary.set_index("bay_id").reindex(BAY_ORDER)
    ax.bar(bay_bar.index, bay_bar["delta_median_chla_recent_minus_historical"], color=[BAY_COLORS[b] for b in bay_bar.index], edgecolor="white")
    ax.axhline(0, color="#555555", linewidth=0.8)
    ax.set_ylabel("Delta median Chl-a")
    ax.set_title("Bay-level median change")
    panel_label(ax, "(c)")
    light_grid(ax)

    ax = fig.add_subplot(gs[1, 1])
    ax.bar(bay_bar.index, bay_bar["delta_hafreq_recent_minus_historical"], color=[BAY_COLORS[b] for b in bay_bar.index], edgecolor="white")
    ax.axhline(0, color="#555555", linewidth=0.8)
    ax.set_ylabel("Delta high-anomaly frequency")
    ax.set_title("Bay-level anomaly-frequency change")
    panel_label(ax, "(d)")
    light_grid(ax)

    save_fig(fig, "fig9_period_extension_change_2003_2024_topjournal")
    return bay_month, cell, bay_summary


def regime_integrated_figure(labels: pd.DataFrame, regimes: pd.DataFrame) -> None:
    work = labels.merge(regimes[["cell_id", "regime"]], on="cell_id", how="left")
    curves = (
        work.groupby(["regime", "month"], dropna=False)
        .agg(median_chla=("chl_a_geo_mean", "median"), q25=("chl_a_geo_mean", lambda s: s.quantile(0.25)), q75=("chl_a_geo_mean", lambda s: s.quantile(0.75)))
        .reset_index()
    )
    fig = plt.figure(figsize=(12.0, 8.0))
    gs = fig.add_gridspec(2, 2, width_ratios=[1.05, 1.0], hspace=0.34, wspace=0.34)

    ax = fig.add_subplot(gs[:, 0])
    for regime in sorted(regimes["regime"].dropna().unique()):
        sub = regimes.loc[regimes["regime"].eq(regime)]
        ax.scatter(sub["lon"], sub["lat"], s=30, color=REGIME_COLORS[regime], edgecolor="white", linewidth=0.35, alpha=0.92, label=f"{regime} (n={len(sub)})")
    ax.set_xlabel("Longitude")
    ax.set_ylabel("Latitude")
    ax.set_title("Spatial organization of seasonal-rhythm types")
    ax.set_aspect("equal", adjustable="box")
    ax.legend(frameon=False, loc="lower right")
    panel_label(ax, "(a)")
    light_grid(ax, axis="both")

    ax = fig.add_subplot(gs[0, 1])
    for regime in sorted(curves["regime"].dropna().unique()):
        sub = curves.loc[curves["regime"].eq(regime)].sort_values("month")
        ax.fill_between(sub["month"], sub["q25"], sub["q75"], color=REGIME_COLORS[regime], alpha=0.16, linewidth=0)
        ax.plot(sub["month"], sub["median_chla"], color=REGIME_COLORS[regime], marker="o", linewidth=1.7, markersize=3.0, label=regime)
    ax.set_xlabel("Month")
    ax.set_ylabel("Chl-a (mg m$^{-3}$)")
    ax.set_title("Seasonal signatures")
    ax.legend(frameon=False, ncol=2)
    panel_label(ax, "(b)")
    light_grid(ax)

    ax = fig.add_subplot(gs[1, 1])
    metric_cols = ["seasonal_amplitude_log_chla", "cv", "hafreq"]
    pretty = ["Amplitude", "CV", "High-anomaly\nfrequency"]
    scaled = regimes[["regime"] + metric_cols].copy()
    for col in metric_cols:
        lo = scaled[col].min()
        hi = scaled[col].max()
        scaled[col] = 0 if hi == lo else (scaled[col] - lo) / (hi - lo)
    med = scaled.groupby("regime")[metric_cols].median().reindex(sorted(regimes["regime"].dropna().unique()))
    x = np.arange(len(metric_cols))
    width = 0.18
    offsets = np.linspace(-1.5 * width, 1.5 * width, len(med.index))
    for offset, regime in zip(offsets, med.index):
        ax.bar(x + offset, med.loc[regime], width=width, color=REGIME_COLORS[regime], label=regime)
    ax.set_xticks(x)
    ax.set_xticklabels(pretty)
    ax.set_ylim(0, 1.05)
    ax.set_ylabel("Scaled median metric")
    ax.set_title("Regime metric fingerprint")
    panel_label(ax, "(c)")
    light_grid(ax)

    save_fig(fig, "fig10_phenology_regime_integrated_2003_2024_topjournal")


def anomaly_sensitivity_figure(labels: pd.DataFrame) -> pd.DataFrame:
    cell = (
        labels.groupby(["cell_id", "bay_id", "bay_name", "lon", "lat"], dropna=False)
        .agg(
            cell_month=("high_anomaly_cell_month", "mean"),
            bay_month=("high_anomaly_bay_month", "mean"),
            regional_month=("high_anomaly_regional_month", "mean"),
        )
        .reset_index()
    )
    cell["definition_spread"] = cell[["cell_month", "bay_month", "regional_month"]].max(axis=1) - cell[["cell_month", "bay_month", "regional_month"]].min(axis=1)
    cell.to_csv(out_dir() / "tables" / "anomaly_definition_cell_frequency_2003_2024.csv", index=False, encoding="utf-8-sig")

    corr = cell[["cell_month", "bay_month", "regional_month"]].corr(method="spearman")
    corr.to_csv(out_dir() / "tables" / "anomaly_definition_spearman_2003_2024.csv", encoding="utf-8-sig")

    fig = plt.figure(figsize=(11.4, 6.8))
    gs = fig.add_gridspec(2, 2, wspace=0.32, hspace=0.36)

    ax = fig.add_subplot(gs[0, 0])
    im = ax.imshow(corr, vmin=0, vmax=1, cmap="YlGnBu")
    ax.set_xticks(np.arange(3))
    ax.set_yticks(np.arange(3))
    labs = ["Cell-month", "Bay-month", "Regional-month"]
    ax.set_xticklabels(labs, rotation=25, ha="right")
    ax.set_yticklabels(labs)
    for i in range(3):
        for j in range(3):
            ax.text(j, i, f"{corr.iloc[i, j]:.2f}", ha="center", va="center", color="#222222")
    ax.set_title("Cell-frequency rank agreement")
    panel_label(ax, "(a)")
    fig.colorbar(im, ax=ax, shrink=0.78, label="Spearman rho")

    ax = fig.add_subplot(gs[0, 1])
    defs = ["cell_month", "bay_month", "regional_month"]
    bp = ax.boxplot([cell[d].dropna() for d in defs], labels=["Cell", "Bay", "Regional"], patch_artist=True)
    for patch, color in zip(bp["boxes"], ["#4E79A7", "#F28E2B", "#59A14F"]):
        patch.set_facecolor(color)
        patch.set_alpha(0.65)
    ax.set_ylabel("Cell high-anomaly frequency")
    ax.set_title("Frequency distributions by threshold design")
    panel_label(ax, "(b)")
    light_grid(ax)

    ax = fig.add_subplot(gs[1, 0])
    bay = cell.groupby("bay_id")["definition_spread"].median().reindex(BAY_ORDER)
    ax.bar(bay.index, bay.values, color=[BAY_COLORS[b] for b in bay.index], edgecolor="white")
    ax.set_ylabel("Median definition spread")
    ax.set_title("Bay-level sensitivity to anomaly definition")
    panel_label(ax, "(c)")
    light_grid(ax)

    ax = fig.add_subplot(gs[1, 1])
    vmax = float(cell["definition_spread"].max()) if len(cell) else 1.0
    sc = ax.scatter(cell["lon"], cell["lat"], c=cell["definition_spread"], cmap="magma_r", s=28, edgecolor="white", linewidth=0.3)
    ax.set_xlabel("Longitude")
    ax.set_ylabel("Latitude")
    ax.set_title("Spatial pattern of definition disagreement")
    ax.set_aspect("equal", adjustable="box")
    panel_label(ax, "(d)")
    light_grid(ax, axis="both")
    fig.colorbar(sc, ax=ax, shrink=0.82, label="Max-min frequency")

    save_fig(fig, "fig11_anomaly_definition_sensitivity_2003_2024_topjournal")
    return cell


def priority_uncertainty_figure(priority: pd.DataFrame) -> pd.DataFrame:
    pr = priority.copy()
    pr["uncertainty_flag"] = np.where(pr["low_conf"].eq(1), "low confidence", np.where(pr["data_conf"] < 1.0, "moderate support", "high support"))
    pr.to_csv(out_dir() / "tables" / "priority_uncertainty_2003_2024.csv", index=False, encoding="utf-8-sig")

    fig = plt.figure(figsize=(11.6, 7.0))
    gs = fig.add_gridspec(2, 2, width_ratios=[1.1, 1.0], wspace=0.32, hspace=0.36)

    ax = fig.add_subplot(gs[:, 0])
    for cls in PRIORITY_ORDER:
        sub = pr.loc[pr["prio_cls"].eq(cls)]
        sizes = 18 + 32 * sub["data_conf"].fillna(0.0)
        ax.scatter(sub["lon"], sub["lat"], s=sizes, color=PRIORITY_COLORS[cls], edgecolor="white", linewidth=0.35, alpha=0.90, label=cls)
    ax.set_xlabel("Longitude")
    ax.set_ylabel("Latitude")
    ax.set_title("Monitoring-priority classes with data-support encoding")
    ax.set_aspect("equal", adjustable="box")
    ax.legend(frameon=False, loc="lower right")
    panel_label(ax, "(a)")
    light_grid(ax, axis="both")

    ax = fig.add_subplot(gs[0, 1])
    for cls in PRIORITY_ORDER:
        sub = pr.loc[pr["prio_cls"].eq(cls)]
        ax.scatter(sub["n_obs"], sub["prio_scr"], s=26, color=PRIORITY_COLORS[cls], edgecolor="white", linewidth=0.25, alpha=0.86, label=cls)
    ax.set_xlabel("Valid cell-month records")
    ax.set_ylabel("Priority score")
    ax.set_title("Priority score versus sampling support")
    panel_label(ax, "(b)")
    light_grid(ax, axis="both")

    ax = fig.add_subplot(gs[1, 1])
    support = pr.groupby(["bay_id", "uncertainty_flag"]).size().unstack(fill_value=0).reindex(BAY_ORDER).fillna(0)
    support_cols = ["high support", "moderate support", "low confidence"]
    for col in support_cols:
        if col not in support.columns:
            support[col] = 0
    bottom = np.zeros(len(support))
    colors = {"high support": "#4E79A7", "moderate support": "#E69F00", "low confidence": "#BDBDBD"}
    x = np.arange(len(support))
    for col in support_cols:
        ax.bar(x, support[col].values, bottom=bottom, color=colors[col], edgecolor="white", label=col)
        bottom += support[col].values
    ax.set_xticks(x)
    ax.set_xticklabels(support.index)
    ax.set_ylabel("Sampling cells")
    ax.set_title("Data-support classes by bay")
    ax.legend(frameon=False)
    panel_label(ax, "(c)")
    light_grid(ax)

    save_fig(fig, "fig12_priority_uncertainty_2003_2024_topjournal")
    return pr


def stability_summary(labels: pd.DataFrame, priority: pd.DataFrame) -> pd.DataFrame:
    work = labels.copy()
    work["period"] = np.select([work["year"] <= 2019, work["year"] >= 2020], ["historical_2003_2019", "extension_2020_2024"], default="other")

    full = work.groupby(["bay_id", "month"])["chl_a_geo_mean"].median().rename("full_2003_2024")
    hist = work.loc[work["period"].eq("historical_2003_2019")].groupby(["bay_id", "month"])["chl_a_geo_mean"].median().rename("historical_2003_2019")
    recent = work.loc[work["period"].eq("extension_2020_2024")].groupby(["bay_id", "month"])["chl_a_geo_mean"].median().rename("extension_2020_2024")
    joined = pd.concat([hist, recent, full], axis=1).reset_index()
    rho_hist_full = joined[["historical_2003_2019", "full_2003_2024"]].corr(method="spearman").iloc[0, 1]
    rho_hist_recent = joined[["historical_2003_2019", "extension_2020_2024"]].corr(method="spearman").iloc[0, 1]

    def peaks(df: pd.DataFrame, label: str) -> pd.DataFrame:
        p = df.loc[df.groupby("bay_id")["median_chla"].idxmax()][["bay_id", "month", "median_chla"]]
        return p.rename(columns={"month": f"peak_month_{label}", "median_chla": f"peak_median_chla_{label}"})

    period_bay_month = (
        work.groupby(["bay_id", "period", "month"], dropna=False)["chl_a_geo_mean"].median().reset_index(name="median_chla")
    )
    hist_peak = peaks(period_bay_month.loc[period_bay_month["period"].eq("historical_2003_2019")], "historical")
    recent_peak = peaks(period_bay_month.loc[period_bay_month["period"].eq("extension_2020_2024")], "recent")
    full_peak = peaks(joined.rename(columns={"full_2003_2024": "median_chla"}), "full")
    peak_comp = hist_peak.merge(recent_peak, on="bay_id", how="outer").merge(full_peak, on="bay_id", how="outer")
    peak_comp["full_peak_matches_historical"] = peak_comp["peak_month_full"].eq(peak_comp["peak_month_historical"])
    peak_comp["recent_peak_matches_historical"] = peak_comp["peak_month_recent"].eq(peak_comp["peak_month_historical"])
    peak_comp.to_csv(out_dir() / "tables" / "bay_peak_stability_2003_2024.csv", index=False, encoding="utf-8-sig")

    old_priority = root_dir() / "output" / "tables_revision" / "monitoring_priority_publication_classes.csv"
    high_mod_overlap = np.nan
    old_common_cells = np.nan
    if old_priority.exists():
        old = pd.read_csv(old_priority)
        old["old_high_or_moderate"] = old.get("publication_priority_class", old.get("monitoring_priority_class", "")).astype(str).str.lower().isin(["high priority", "moderate priority", "higher", "moderate"])
        new = priority[["cell_id", "prio_cls"]].copy()
        new["new_high_or_moderate"] = new["prio_cls"].isin(["High priority", "Moderate priority"])
        comp = old[["cell_id", "old_high_or_moderate"]].merge(new[["cell_id", "new_high_or_moderate"]], on="cell_id", how="inner")
        old_common_cells = len(comp)
        if len(comp):
            high_mod_overlap = float((comp["old_high_or_moderate"] & comp["new_high_or_moderate"]).sum() / max(comp["old_high_or_moderate"].sum(), 1))
        comp.to_csv(out_dir() / "tables" / "priority_stability_old2019_vs_updated2024_common_cells.csv", index=False, encoding="utf-8-sig")

    rows = [
        {"metric": "spearman_bay_month_median_historical_vs_full", "value": rho_hist_full},
        {"metric": "spearman_bay_month_median_historical_vs_recent", "value": rho_hist_recent},
        {"metric": "n_bays_full_peak_matches_historical", "value": int(peak_comp["full_peak_matches_historical"].sum())},
        {"metric": "n_bays_recent_peak_matches_historical", "value": int(peak_comp["recent_peak_matches_historical"].sum())},
        {"metric": "old2019_updated2024_common_cells_for_priority_comparison", "value": old_common_cells},
        {"metric": "old_high_or_moderate_retention_fraction", "value": high_mod_overlap},
    ]
    summary = pd.DataFrame(rows)
    summary.to_csv(out_dir() / "tables" / "stability_summary_2003_2024.csv", index=False, encoding="utf-8-sig")
    return summary


def write_data_manifest() -> None:
    figure_sources = [
        ("fig0_common_cell_qc_2003_2024_topjournal", "common_cell_qc_spatial_2003_2024.csv; raw_record_count_by_year_bay_2003_2024.csv", "real", "Raw 2003-2019 CSV and 2020-2024 GEE CSV exports"),
        ("fig1_data_availability_sampling_support_2003_2024_topjournal", "primary_analysis_dataset_2003_2024.csv; cell_counts_by_bay_2003_2024.csv", "real", "Primary common-cell dataset"),
        ("fig2_bay_monthly_chla_climatology_2003_2024_topjournal", "bay_monthly_chla_climatology_2003_2024.csv", "real", "Recomputed bay-month climatology"),
        ("fig3_spatial_chla_phenological_regimes_2003_2024_topjournal", "cell_phenology_regimes_2003_2024.csv", "real", "Recomputed cell phenology regimes"),
        ("fig4_seasonal_signatures_phenological_metrics_2003_2024_topjournal", "chla_anomaly_labels_2003_2024.csv; cell_phenology_regimes_2003_2024.csv", "real", "Recomputed labels and regimes"),
        ("fig5_high_chla_anomaly_definition_comparison_2003_2024_topjournal", "chla_anomaly_labels_2003_2024.csv", "real", "Recomputed P90 anomaly labels"),
        ("fig6_monitoring_priority_spatial_map_2003_2024_topjournal", "monitoring_priority_cells_2003_2024.csv", "real", "Recomputed monitoring-priority cells"),
        ("fig7_monitoring_priority_composition_by_bay_2003_2024_topjournal", "monitoring_priority_cells_2003_2024.csv", "real", "Recomputed monitoring-priority cells"),
        ("fig8_exploratory_ml_diagnostics_2003_2024_topjournal", "ml_performance_2003_2024.csv; ml_calibration_2003_2024.csv; ml_permutation_importance_2003_2024.csv", "real", "Exploratory ML diagnostics"),
        ("fig9_period_extension_change_2003_2024_topjournal", "bay_month_period_change_2003_2024.csv; cell_period_change_2003_2024.csv", "real", "Historical and extension-period comparison"),
        ("fig10_phenology_regime_integrated_2003_2024_topjournal", "chla_anomaly_labels_2003_2024.csv; cell_phenology_regimes_2003_2024.csv", "real", "Integrated regime figure"),
        ("fig11_anomaly_definition_sensitivity_2003_2024_topjournal", "anomaly_definition_cell_frequency_2003_2024.csv; anomaly_definition_spearman_2003_2024.csv", "real", "Anomaly-definition sensitivity tables"),
        ("fig12_priority_uncertainty_2003_2024_topjournal", "priority_uncertainty_2003_2024.csv", "real", "Priority classes with data-support fields"),
    ]
    rows = []
    for fig_name, data_file, status, source in figure_sources:
        rows.append(
            {
                "Figure": fig_name,
                "Data file": data_file,
                "Real/mock": status,
                "Source": source,
                "Script": Path(__file__).name,
                "Outputs": "; ".join(
                    [
                        f"figures/{fig_name}.png",
                        f"figures/{fig_name}.pdf",
                        f"figures/{fig_name}.svg",
                    ]
                ),
            }
        )
    manifest = pd.DataFrame(rows)
    manifest.to_csv(out_dir() / "figures" / "data_manifest_2003_2024_topjournal.csv", index=False, encoding="utf-8-sig")
    lines = [
        "# Figure Data Manifest, 2003-2024",
        "",
        "| Figure | Data file | Real/mock | Source | Script | Outputs |",
        "| --- | --- | --- | --- | --- | --- |",
    ]
    for row in rows:
        lines.append(
            f"| {row['Figure']} | {row['Data file']} | {row['Real/mock']} | {row['Source']} | {row['Script']} | {row['Outputs']} |"
        )
    (out_dir() / "figures" / "data_manifest_2003_2024_topjournal.md").write_text("\n".join(lines) + "\n", encoding="utf-8")

    figure_rows = []
    for path in sorted((out_dir() / "figures").glob("*_2003_2024_topjournal.png")):
        figure_rows.append(
            {
                "figure_png": path.name,
                "pdf": path.with_suffix(".pdf").name if path.with_suffix(".pdf").exists() else "",
                "svg": path.with_suffix(".svg").name if path.with_suffix(".svg").exists() else "",
            }
        )
    pd.DataFrame(figure_rows).to_csv(out_dir() / "figures" / "figure_manifest_2003_2024_topjournal.csv", index=False, encoding="utf-8-sig")


def write_audit_report(qc_cells: pd.DataFrame, stability: pd.DataFrame, priority: pd.DataFrame) -> None:
    qc = load_csv("dataset_qc_summary_2003_2024.csv").set_index("metric")["value"].to_dict()
    mismatch = load_csv("cell_id_mismatch_report_2003_2024.csv")
    sensitivity = load_csv("sensitivity_all_available_vs_common_2003_2024.csv")
    ml_perf = load_csv("ml_performance_2003_2024.csv")
    sens_ml_path = out_dir() / "tables" / "ml_sensitivity_no_meteo_2003_2024.csv"
    sens_ml = pd.read_csv(sens_ml_path) if sens_ml_path.exists() else pd.DataFrame()
    best = ml_perf.loc[ml_perf["validation"].eq("temporal_holdout_2020_2024")].sort_values("roc_auc", ascending=False).iloc[0]
    best_no = None
    if "roc_auc" in sens_ml.columns and "validation" in sens_ml.columns:
        best_no = sens_ml.loc[sens_ml["validation"].eq("temporal_holdout_2020_2024")].sort_values("roc_auc", ascending=False).iloc[0]

    stability_dict = stability.set_index("metric")["value"].to_dict()
    old_only = qc_cells.loc[qc_cells["status"].eq("old_only_missing_2020_2024"), "cell_id"].astype(str).tolist()
    high_mod = priority.loc[priority["prio_cls"].isin(["High priority", "Moderate priority"])]
    high_mod_bays = high_mod.groupby("bay_id")["cell_id"].nunique().sort_values(ascending=False)

    lines = [
        "# Top-Journal Audit and Stability Report, 2003-2024",
        "",
        "## Audit Verdict",
        "",
        "The 2003-2024 workflow is reproducible from the existing project scripts. The primary analysis uses common sampling cells, while all-available cells are retained only for sensitivity assessment.",
        "",
        "## Dataset Audit",
        "",
        f"- Old raw records, 2003-2019: {int(qc['old_raw_records_2003_2019']):,}",
        f"- New raw records, 2020-2024: {int(qc['new_raw_records_2020_2024']):,}",
        f"- Final merged valid records: {int(qc['final_merged_valid_records']):,}",
        f"- Primary common-cell records: {int(qc['primary_records']):,}",
        f"- Old cells: {int(qc['old_unique_cells'])}; new cells: {int(qc['new_unique_cells'])}; common cells: {int(qc['common_unique_cells'])}.",
        f"- Old-only cells absent from 2020-2024 export: {', '.join(old_only) if old_only else 'None'}.",
        f"- Cell-ID mismatch table rows: {len(mismatch):,}.",
        "",
        "## Common-Cell Sensitivity",
        "",
        f"- Maximum absolute bay median-Chl-a difference between all-available and common-cell summaries: {sensitivity['median_chla_diff_all_minus_primary'].abs().max():.4f} mg m^-3.",
        f"- Maximum absolute bay high-anomaly-frequency difference between all-available and common-cell summaries: {sensitivity['hafreq_diff_all_minus_primary'].abs().max():.4f}.",
        "",
        "## 2003-2019 Versus 2003-2024 Stability",
        "",
        f"- Spearman correlation of bay-month median Chl-a, historical versus full period: {stability_dict['spearman_bay_month_median_historical_vs_full']:.3f}.",
        f"- Spearman correlation of bay-month median Chl-a, historical versus 2020-2024 extension period: {stability_dict['spearman_bay_month_median_historical_vs_recent']:.3f}.",
        f"- Bays whose full-period peak month matches the historical peak month: {int(stability_dict['n_bays_full_peak_matches_historical'])} of {len(BAY_ORDER)}.",
        f"- Previous high/moderate priority retention among comparable old cells: {stability_dict['old_high_or_moderate_retention_fraction']:.3f}.",
        "",
        "Interpretation: the full-period seasonal structure is broadly stable relative to 2003-2019, but the 2020-2024 extension introduces enough cell-level and bay-month contrast to justify explicit extension-period figures rather than simply changing date labels.",
        "",
        "## Monitoring-Priority Pattern",
        "",
        "High and moderate screening-priority cells by bay:",
        "",
        high_mod_bays.to_string(),
        "",
        "These are screening categories for field-monitoring prioritization, not diagnoses of nutrients, pollution, eutrophication, red tides, harmful algal blooms, or causal ecosystem degradation.",
        "",
        "## Exploratory ML Diagnostics",
        "",
        f"- Best temporal-holdout model with meteorological predictors: {best['model']} (ROC-AUC={best['roc_auc']:.3f}, PR-AUC={best['pr_auc']:.3f}, Brier={best['brier']:.3f}).",
    ]
    if best_no is not None:
        lines.append(f"- Best no-meteorology temporal-holdout sensitivity model: {best_no['model']} (ROC-AUC={best_no['roc_auc']:.3f}).")
    lines.extend(
        [
            "",
            "ML outputs are exploratory association diagnostics only; they are not causal inference and not operational forecasts.",
            "",
            "## Top-Journal Figure Set",
            "",
            "- fig0_common_cell_qc_2003_2024_topjournal",
            "- fig9_period_extension_change_2003_2024_topjournal",
            "- fig10_phenology_regime_integrated_2003_2024_topjournal",
            "- fig11_anomaly_definition_sensitivity_2003_2024_topjournal",
            "- fig12_priority_uncertainty_2003_2024_topjournal",
            "",
        ]
    )
    report = "\n".join(lines)
    (out_dir() / "reports" / "topjournal_audit_and_stability_report_2003_2024.md").write_text(report, encoding="utf-8")

    notes_path = out_dir() / "reports" / "manuscript_update_notes_2003_2024.md"
    if notes_path.exists():
        notes = notes_path.read_text(encoding="utf-8").rstrip()
        marker = "\n## Top-Journal Audit Addendum"
        if marker in notes:
            notes = notes.split(marker, 1)[0].rstrip()
        addendum = [
            "",
            "## Top-Journal Audit Addendum",
            "",
            f"The full 2003-2024 bay-month seasonal structure remains close to the historical 2003-2019 structure (Spearman rho = {stability_dict['spearman_bay_month_median_historical_vs_full']:.3f}), while the extension-period contrast is now reported explicitly in the period-change figure.",
            f"The common-cell sensitivity check shows a maximum bay-level median Chl-a difference of {sensitivity['median_chla_diff_all_minus_primary'].abs().max():.4f} mg m^-3 between all-available and common-cell summaries, supporting the common-cell strategy for the main analysis.",
            "The additional figures make the cell-set audit, extension-period contrast, anomaly-definition sensitivity, and monitoring-priority uncertainty visible rather than treating them as hidden preprocessing details.",
            "",
        ]
        notes_path.write_text(notes + "\n" + "\n".join(addendum), encoding="utf-8")
        (out_dir() / "manuscript_update_notes_2003_2024.md").write_text(notes + "\n" + "\n".join(addendum), encoding="utf-8")


def main() -> None:
    setup_style()
    labels = load_csv("chla_anomaly_labels_2003_2024.csv")
    regimes = load_csv("cell_phenology_regimes_2003_2024.csv")
    priority = load_csv("monitoring_priority_cells_2003_2024.csv")

    qc_cells = common_cell_qc_figure()
    period_change_figure(labels)
    regime_integrated_figure(labels, regimes)
    anomaly_sensitivity_figure(labels)
    priority_aug = priority_uncertainty_figure(priority)
    stability = stability_summary(labels, priority)
    write_data_manifest()
    write_audit_report(qc_cells, stability, priority_aug)
    print("[05] Saved extra top-journal figures, data manifest, and audit/stability report")


if __name__ == "__main__":
    main()
