from __future__ import annotations

from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd


BAY_ORDER = ["DSB", "XMB", "QZB", "MZB", "XHB", "LYB", "SSB"]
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
    for sub in ["figures", "tables", "reports"]:
        (out / sub).mkdir(parents=True, exist_ok=True)
    return out


def setup_style() -> None:
    plt.rcParams.update(
        {
            "font.family": "DejaVu Sans",
            "font.size": 9,
            "axes.titlesize": 10,
            "axes.labelsize": 9,
            "xtick.labelsize": 8,
            "ytick.labelsize": 8,
            "legend.fontsize": 8,
            "axes.linewidth": 0.8,
            "axes.spines.top": False,
            "axes.spines.right": False,
            "figure.facecolor": "white",
            "axes.facecolor": "white",
            "savefig.facecolor": "white",
        }
    )


def save_fig(fig: plt.Figure, name: str) -> None:
    path = out_dir() / "figures" / name
    fig.savefig(path.with_suffix(".png"), dpi=600, bbox_inches="tight")
    fig.savefig(path.with_suffix(".pdf"), bbox_inches="tight")
    fig.savefig(path.with_suffix(".svg"), bbox_inches="tight")
    plt.close(fig)


def panel_label(ax, label: str) -> None:
    ax.text(-0.12, 1.06, label, transform=ax.transAxes, fontsize=11, fontweight="bold", va="top", ha="left")


def light_grid(ax) -> None:
    ax.grid(axis="y", color="#E6E6E6", linewidth=0.6)
    ax.tick_params(length=3, width=0.7)


def load_all() -> dict[str, pd.DataFrame]:
    base = out_dir()
    return {
        "primary": pd.read_csv(base / "data" / "primary_analysis_dataset_2003_2024.csv"),
        "qc": pd.read_csv(base / "tables" / "dataset_qc_summary_2003_2024.csv"),
        "cell_counts": pd.read_csv(base / "tables" / "cell_counts_by_bay_2003_2024.csv"),
        "clim": pd.read_csv(base / "tables" / "bay_monthly_chla_climatology_2003_2024.csv"),
        "labels": pd.read_csv(base / "tables" / "chla_anomaly_labels_2003_2024.csv"),
        "regimes": pd.read_csv(base / "tables" / "cell_phenology_regimes_2003_2024.csv"),
        "metrics": pd.read_csv(base / "tables" / "phenology_metrics_2003_2024.csv"),
        "cluster_eval": pd.read_csv(base / "tables" / "cluster_evaluation_2003_2024.csv"),
        "priority": pd.read_csv(base / "tables" / "monitoring_priority_cells_2003_2024.csv"),
        "priority_bay": pd.read_csv(base / "tables" / "monitoring_priority_by_bay_2003_2024.csv"),
        "ml_perf": pd.read_csv(base / "tables" / "ml_performance_2003_2024.csv"),
        "ml_cal": pd.read_csv(base / "tables" / "ml_calibration_2003_2024.csv"),
        "ml_imp": pd.read_csv(base / "tables" / "ml_permutation_importance_2003_2024.csv"),
    }


def fig1_data_availability(data: dict[str, pd.DataFrame]) -> None:
    df = data["primary"].copy()
    heat = df.groupby(["year", "month"]).size().unstack(fill_value=0)
    fig = plt.figure(figsize=(10.8, 6.2))
    gs = fig.add_gridspec(2, 2, height_ratios=[1.1, 1.0], width_ratios=[1.35, 1.0], hspace=0.35, wspace=0.32)
    ax = fig.add_subplot(gs[:, 0])
    im = ax.imshow(heat.T, aspect="auto", cmap="viridis", origin="lower")
    ax.set_yticks(range(12))
    ax.set_yticklabels(range(1, 13))
    ax.set_xticks(range(len(heat.index)))
    ax.set_xticklabels(heat.index.astype(int), rotation=90)
    ax.set_xlabel("Year")
    ax.set_ylabel("Month")
    ax.set_title("Monthly sampling support")
    panel_label(ax, "(a)")
    cb = fig.colorbar(im, ax=ax, shrink=0.78)
    cb.set_label("Valid cell-month records")

    ax = fig.add_subplot(gs[0, 1])
    counts = data["cell_counts"].set_index("bay_id").reindex(BAY_ORDER).dropna(subset=["n_cells"])
    ax.bar(counts.index, counts["n_cells"], color="#4E79A7")
    ax.set_ylabel("Sampling cells")
    ax.set_title("Cell count by bay")
    panel_label(ax, "(b)")
    light_grid(ax)

    ax = fig.add_subplot(gs[1, 1])
    ax.hist(df["n_chl_days"].dropna(), bins=np.arange(0, df["n_chl_days"].max() + 2) - 0.5, color="#59A14F", edgecolor="white")
    ax.set_xlabel("n_chl_days")
    ax.set_ylabel("Cell-month records")
    ax.set_title("Monthly Chl-a observation days")
    panel_label(ax, "(c)")
    light_grid(ax)
    save_fig(fig, "fig1_data_availability_sampling_support_2003_2024_topjournal")


def fig2_bay_climatology(data: dict[str, pd.DataFrame]) -> None:
    clim = data["clim"]
    fig, axes = plt.subplots(2, 4, figsize=(12.0, 6.2), sharex=True, sharey=True)
    colors = ["#4E79A7", "#59A14F", "#F28E2B", "#E15759", "#76B7B2", "#B07AA1", "#9C755F"]
    for i, bay in enumerate(BAY_ORDER):
        ax = axes.flat[i]
        sub = clim.loc[clim["bay_id"].eq(bay)].sort_values("month")
        if sub.empty:
            ax.axis("off")
            continue
        color = colors[i % len(colors)]
        ax.fill_between(sub["month"], sub["q25_chla"], sub["q75_chla"], color=color, alpha=0.22, linewidth=0)
        ax.plot(sub["month"], sub["median_chla"], marker="o", color=color, linewidth=1.7, markersize=3.2)
        peak = sub.loc[sub["median_chla"].idxmax()]
        ax.scatter([peak["month"]], [peak["median_chla"]], marker="^", s=45, color="#222222", zorder=4)
        ax.set_title(bay)
        ax.set_xticks([1, 3, 5, 7, 9, 11])
        light_grid(ax)
    axes.flat[-1].axis("off")
    fig.supxlabel("Month")
    fig.supylabel("Chl-a (mg m$^{-3}$)")
    save_fig(fig, "fig2_bay_monthly_chla_climatology_2003_2024_topjournal")


def fig3_regime_map(data: dict[str, pd.DataFrame]) -> None:
    regimes = data["regimes"]
    fig, ax = plt.subplots(figsize=(7.0, 6.8))
    for regime in sorted(regimes["regime"].dropna().unique()):
        sub = regimes.loc[regimes["regime"].eq(regime)]
        ax.scatter(sub["lon"], sub["lat"], s=28, color=REGIME_COLORS[regime], edgecolor="white", linewidth=0.35, alpha=0.92, label=f"{regime}: {sub['reg_nm'].iloc[0]}")
    ax.set_xlabel("Longitude")
    ax.set_ylabel("Latitude")
    ax.set_title("Spatial distribution of Chl-a seasonal rhythm types")
    ax.legend(loc="upper left", bbox_to_anchor=(1.02, 1.0), frameon=False)
    ax.set_aspect("equal", adjustable="box")
    light_grid(ax)
    save_fig(fig, "fig3_spatial_chla_phenological_regimes_2003_2024_topjournal")


def fig4_regime_signatures(data: dict[str, pd.DataFrame]) -> None:
    labels = data["labels"].merge(data["regimes"][["cell_id", "regime"]], on="cell_id", how="left")
    curves = labels.groupby(["regime", "month"])["chl_a_geo_mean"].median().reset_index()
    regimes = data["regimes"]
    fig = plt.figure(figsize=(11.6, 7.0))
    gs = fig.add_gridspec(2, 2, height_ratios=[1.0, 1.05], hspace=0.36, wspace=0.30)
    ax = fig.add_subplot(gs[0, 0])
    for regime in sorted(curves["regime"].dropna().unique()):
        sub = curves.loc[curves["regime"].eq(regime)].sort_values("month")
        ax.plot(sub["month"], sub["chl_a_geo_mean"], marker="o", color=REGIME_COLORS[regime], linewidth=1.8, markersize=3.2, label=regime)
    ax.set_xlabel("Month")
    ax.set_ylabel("Median Chl-a (mg m$^{-3}$)")
    ax.set_title("Seasonal Chl-a signatures")
    panel_label(ax, "(a)")
    ax.legend(frameon=False, ncol=2)
    light_grid(ax)

    ax = fig.add_subplot(gs[0, 1])
    counts = regimes["regime"].value_counts().sort_index()
    ax.bar(counts.index, counts.values, color=[REGIME_COLORS[x] for x in counts.index])
    ax.set_ylabel("Sampling cells")
    ax.set_title("Regime sample sizes")
    panel_label(ax, "(b)")
    light_grid(ax)

    metric_info = [
        ("seasonal_amplitude_log_chla", "Seasonal amplitude (log Chl-a)"),
        ("cv", "Coefficient of variation"),
        ("peak_month", "Peak month"),
        ("hafreq", "High-anomaly frequency"),
    ]
    for j, (metric, label) in enumerate(metric_info):
        ax = fig.add_subplot(gs[1, j // 2] if j < 2 else gs[1, j - 2])
    plt.close(fig)

    fig, axes = plt.subplots(2, 3, figsize=(12.0, 7.0))
    ax = axes[0, 0]
    for regime in sorted(curves["regime"].dropna().unique()):
        sub = curves.loc[curves["regime"].eq(regime)].sort_values("month")
        ax.plot(sub["month"], sub["chl_a_geo_mean"], marker="o", color=REGIME_COLORS[regime], linewidth=1.8, markersize=3.2, label=regime)
    ax.set_xlabel("Month")
    ax.set_ylabel("Median Chl-a (mg m$^{-3}$)")
    ax.set_title("Seasonal Chl-a signatures")
    panel_label(ax, "(a)")
    ax.legend(frameon=False, ncol=2)
    light_grid(ax)

    axes[0, 1].bar(counts.index, counts.values, color=[REGIME_COLORS[x] for x in counts.index])
    axes[0, 1].set_ylabel("Sampling cells")
    axes[0, 1].set_title("Regime sample sizes")
    panel_label(axes[0, 1], "(b)")
    light_grid(axes[0, 1])

    axes[0, 2].axis("off")
    for ax, (metric, label), lab in zip(axes[1, :], metric_info[:3], ["(c)", "(d)", "(e)"]):
        data_box = [regimes.loc[regimes["regime"].eq(r), metric].dropna() for r in sorted(regimes["regime"].dropna().unique())]
        bp = ax.boxplot(data_box, labels=sorted(regimes["regime"].dropna().unique()), patch_artist=True)
        for patch, regime in zip(bp["boxes"], sorted(regimes["regime"].dropna().unique())):
            patch.set_facecolor(REGIME_COLORS[regime])
            patch.set_alpha(0.65)
        ax.set_ylabel(label)
        panel_label(ax, lab)
        light_grid(ax)
    fig.tight_layout()
    save_fig(fig, "fig4_seasonal_signatures_phenological_metrics_2003_2024_topjournal")


def fig5_anomaly_definitions(data: dict[str, pd.DataFrame]) -> None:
    labels = data["labels"]
    cell = (
        labels.groupby(["cell_id", "bay_id"], dropna=False)
        .agg(
            cell_month=("high_anomaly_cell_month", "mean"),
            bay_month=("high_anomaly_bay_month", "mean"),
            regional_month=("high_anomaly_regional_month", "mean"),
        )
        .reset_index()
    )
    fig, axes = plt.subplots(1, 3, figsize=(12.0, 4.2))
    defs = [("cell_month", "Cell-month P90"), ("bay_month", "Bay-month P90"), ("regional_month", "Regional-month P90")]
    bp = axes[0].boxplot([cell[d[0]].dropna() for d in defs], labels=[d[1].replace(" P90", "") for d in defs], patch_artist=True)
    for patch, color in zip(bp["boxes"], ["#4E79A7", "#F28E2B", "#59A14F"]):
        patch.set_facecolor(color)
        patch.set_alpha(0.65)
    axes[0].set_ylabel("Cell high-anomaly frequency")
    axes[0].set_title("Cell-level contrast")
    panel_label(axes[0], "(a)")
    light_grid(axes[0])

    bay = labels.groupby("bay_id").agg(
        cell_month=("high_anomaly_cell_month", "mean"),
        bay_month=("high_anomaly_bay_month", "mean"),
        regional_month=("high_anomaly_regional_month", "mean"),
    ).reindex(BAY_ORDER)
    bay[["cell_month", "bay_month", "regional_month"]].plot(kind="bar", ax=axes[1], color=["#4E79A7", "#F28E2B", "#59A14F"])
    axes[1].set_ylabel("Bay high-anomaly frequency")
    axes[1].set_title("Bay-level sensitivity")
    axes[1].legend(frameon=False, fontsize=7)
    panel_label(axes[1], "(b)")
    light_grid(axes[1])

    axes[2].scatter(cell["bay_month"], cell["regional_month"], c="#4E79A7", s=24, alpha=0.8, edgecolor="white", linewidth=0.25)
    axes[2].plot([0, max(cell["bay_month"].max(), cell["regional_month"].max())], [0, max(cell["bay_month"].max(), cell["regional_month"].max())], color="#555555", linestyle="--", linewidth=1)
    axes[2].set_xlabel("Bay-month P90 frequency")
    axes[2].set_ylabel("Regional-month P90 frequency")
    axes[2].set_title("Cell-frequency comparison")
    panel_label(axes[2], "(c)")
    light_grid(axes[2])
    fig.tight_layout()
    save_fig(fig, "fig5_high_chla_anomaly_definition_comparison_2003_2024_topjournal")


def fig6_priority_map(data: dict[str, pd.DataFrame]) -> None:
    pr = data["priority"]
    fig, ax = plt.subplots(figsize=(7.0, 6.8))
    for cls in PRIORITY_ORDER:
        sub = pr.loc[pr["prio_cls"].eq(cls)]
        ax.scatter(sub["lon"], sub["lat"], s=30, color=PRIORITY_COLORS[cls], edgecolor="white", linewidth=0.35, alpha=0.92, label=cls)
    ax.set_xlabel("Longitude")
    ax.set_ylabel("Latitude")
    ax.set_title("Monitoring-priority classes based on recurrent high Chl-a signals")
    ax.legend(loc="upper left", bbox_to_anchor=(1.02, 1.0), frameon=False)
    ax.set_aspect("equal", adjustable="box")
    light_grid(ax)
    save_fig(fig, "fig6_monitoring_priority_spatial_map_2003_2024_topjournal")


def fig7_priority_composition(data: dict[str, pd.DataFrame]) -> None:
    pr = data["priority"]
    table = pr.groupby(["bay_id", "prio_cls"]).size().unstack(fill_value=0).reindex(BAY_ORDER).fillna(0)
    for cls in PRIORITY_ORDER:
        if cls not in table.columns:
            table[cls] = 0
    table = table[PRIORITY_ORDER]
    fig, ax = plt.subplots(figsize=(8.2, 4.6))
    bottom = np.zeros(len(table))
    x = np.arange(len(table))
    for cls in PRIORITY_ORDER:
        ax.bar(x, table[cls].values, bottom=bottom, label=cls, color=PRIORITY_COLORS[cls])
        bottom += table[cls].values
    ax.set_xticks(x)
    ax.set_xticklabels(table.index)
    ax.set_ylabel("Sampling cells")
    ax.set_title("Monitoring-priority composition by bay")
    ax.legend(frameon=False, ncol=2, loc="upper right")
    light_grid(ax)
    fig.tight_layout()
    save_fig(fig, "fig7_monitoring_priority_composition_by_bay_2003_2024_topjournal")


def fig8_ml_diagnostics(data: dict[str, pd.DataFrame]) -> None:
    perf = data["ml_perf"]
    cal = data["ml_cal"]
    imp = data["ml_imp"].sort_values("importance_mean", ascending=True)
    fig = plt.figure(figsize=(11.8, 8.2))
    gs = fig.add_gridspec(2, 2, height_ratios=[1.0, 1.25], hspace=0.42, wspace=0.30)
    ax = fig.add_subplot(gs[0, 0])
    sub = perf.loc[perf["validation"].isin(["stratified_random_split", "bay_grouped_leave_one_bay_out", "temporal_holdout_2020_2024"])].copy()
    sub["validation_label"] = sub["validation"].map(
        {
            "bay_grouped_leave_one_bay_out": "Bay grouped",
            "stratified_random_split": "Random split",
            "temporal_holdout_2020_2024": "2020-2024 holdout",
        }
    )
    pivot = sub.pivot_table(index="model", columns="validation_label", values="roc_auc")
    pivot = pivot.reindex(["Logistic Regression", "Random Forest", "HistGradientBoosting"])
    pivot = pivot[["Bay grouped", "Random split", "2020-2024 holdout"]]
    pivot.plot(kind="bar", ax=ax, color=["#4E79A7", "#F28E2B", "#59A14F"])
    ax.axhline(0.5, color="#666666", linestyle="--", linewidth=0.9)
    ax.set_ylim(0, 1)
    ax.set_ylabel("ROC-AUC")
    ax.set_xlabel("")
    ax.set_title("Classification performance")
    ax.legend(frameon=False, fontsize=7, loc="upper left", bbox_to_anchor=(0.0, 1.02), ncol=1)
    ax.tick_params(axis="x", rotation=20)
    panel_label(ax, "(a)")
    light_grid(ax)

    ax = fig.add_subplot(gs[0, 1])
    subcal = cal.loc[cal["validation"].eq("temporal_holdout_2020_2024")]
    for model, color in zip(["Logistic Regression", "Random Forest", "HistGradientBoosting"], ["#4E79A7", "#F28E2B", "#59A14F"]):
        c = subcal.loc[subcal["model"].eq(model)].sort_values("mean_predicted")
        if not c.empty:
            ax.plot(c["mean_predicted"], c["observed_frequency"], marker="o", linewidth=1.5, markersize=3.2, color=color, label=model)
    ax.plot([0, 1], [0, 1], color="#555555", linestyle="--", linewidth=1)
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.set_xlabel("Predicted probability")
    ax.set_ylabel("Observed frequency")
    ax.set_title("Temporal-holdout calibration")
    ax.legend(frameon=False, fontsize=7)
    panel_label(ax, "(b)")
    light_grid(ax)

    ax = fig.add_subplot(gs[1, :])
    labels = [x.replace("_", " ") for x in imp["feature"]]
    ax.barh(labels, imp["importance_mean"], xerr=imp["importance_sd"], color="#4E79A7", alpha=0.9)
    ax.axvline(0, color="#555555", linewidth=0.8)
    ax.set_xlabel("Permutation importance, ROC-AUC decrease")
    ax.set_title("Temporal-holdout permutation importance")
    panel_label(ax, "(c)")
    light_grid(ax)
    fig.tight_layout()
    save_fig(fig, "fig8_exploratory_ml_diagnostics_2003_2024_topjournal")
    fig_path = out_dir() / "figures" / "fig8_exploratory_ml_diagnostics_2003_2024_topjournal"
    for suffix in [".png", ".pdf", ".svg"]:
        target = out_dir() / "figures" / f"fig_ml_diagnostics_2003_2024_topjournal{suffix}"
        target.write_bytes(fig_path.with_suffix(suffix).read_bytes())


def manuscript_update_notes(data: dict[str, pd.DataFrame]) -> None:
    out = out_dir()
    qc = data["qc"].set_index("metric")["value"].to_dict()
    clim = data["clim"]
    regimes = data["regimes"]
    priority = data["priority"]
    perf = data["ml_perf"]
    sens_path = out / "tables" / "ml_sensitivity_no_meteo_2003_2024.csv"
    sens = pd.read_csv(sens_path) if sens_path.exists() else pd.DataFrame()
    bay_peak = clim.loc[clim.groupby("bay_id")["median_chla"].idxmax()][["bay_id", "month", "median_chla"]].sort_values("bay_id")
    reg_counts = regimes["regime"].value_counts().sort_index()
    pr_counts = priority["prio_cls"].value_counts()
    best = perf.loc[perf["validation"].eq("temporal_holdout_2020_2024")].sort_values("roc_auc", ascending=False).iloc[0]
    best_no = None
    if "run" in sens.columns and "roc_auc" in sens.columns:
        best_no = sens.loc[sens["validation"].eq("temporal_holdout_2020_2024")].sort_values("roc_auc", ascending=False).iloc[0]

    old_priority_path = root_dir() / "output" / "tables_revision" / "monitoring_priority_publication_classes.csv"
    old_note = "The old 2003-2019 priority table was not available for automated comparison."
    if old_priority_path.exists():
        old = pd.read_csv(old_priority_path)
        old_note = (
            f"The previous 2003-2019 workflow used {old['cell_id'].nunique()} cells; the updated common-cell analysis uses "
            f"{int(qc.get('common_unique_cells', np.nan))} cells after excluding cells absent from the 2020-2024 export."
        )

    lines = [
        "# Manuscript Update Notes, 2003-2024",
        "",
        "## Updated Analysis Period",
        "",
        "The analysis period has been extended from 2003-2019 to 2003-2024. The main analysis uses the common sampling-cell set shared by the original and newly exported GEE datasets.",
        "",
        "## Updated Dataset Numbers",
        "",
        f"- Old raw records: {int(qc['old_raw_records_2003_2019']):,}",
        f"- New raw records: {int(qc['new_raw_records_2020_2024']):,}",
        f"- Final merged valid records: {int(qc['final_merged_valid_records']):,}",
        f"- Primary common-cell records: {int(qc['primary_records']):,}",
        f"- Old cells: {int(qc['old_unique_cells'])}; new cells: {int(qc['new_unique_cells'])}; common cells: {int(qc['common_unique_cells'])}.",
        "",
        "## Main Chl-a Seasonal Patterns",
        "",
        bay_peak.to_string(index=False),
        "",
        "## Updated Seasonal Rhythm Types",
        "",
        reg_counts.to_string(),
        "",
        "The four-regime structure remains usable as an exploratory seasonal-rhythm classification, with labels assigned by ecological meaning rather than raw K-means label number.",
        "",
        "## Updated Monitoring-Priority Findings",
        "",
        pr_counts.to_string(),
        "",
        "Monitoring-priority classes remain screening categories for prioritizing observation and field verification. They are not direct evidence of eutrophication, pollution, red tides, harmful algal blooms, or causal degradation.",
        "",
        "## Updated Machine-Learning Findings",
        "",
        f"The best main temporal-holdout model was {best['model']} with ROC-AUC={best['roc_auc']:.3f}, PR-AUC={best['pr_auc']:.3f}, and Brier score={best['brier']:.3f}.",
    ]
    if best_no is not None:
        lines.append(f"The no-meteorology sensitivity run gave best temporal-holdout ROC-AUC={best_no['roc_auc']:.3f} using {best_no['model']}, indicating that the exploratory association pattern did not depend solely on ERA5 transition variables.")
    lines.extend(
        [
            "",
            "## Comparison With 2003-2019 Results",
            "",
            old_note,
            "The main storyline remains similar: spatially heterogeneous seasonal Chl-a rhythms, sensitivity of high-anomaly hotspots to anomaly definition, and monitoring-priority zones framed as screening outputs. The added 2020-2024 period strengthens the need to report cell-set consistency and ERA5 transition sensitivity.",
            "",
            "## Draft Text Blocks",
            "",
            "### Abstract",
            "",
            "We extended a cell-based satellite-derived chlorophyll-a (Chl-a) monitoring framework for typical Fujian coastal bays to 2003-2024. Monthly geometric-mean Chl-a records were used to characterize bay-scale climatology, cell-level seasonal rhythm types, percentile-based high-anomaly patterns, and monitoring-priority classes. Because the 2020-2024 export contained 122 cells compared with 125 cells in the original dataset, the primary analysis used the 122 common cells and retained all available cells for sensitivity checking. The updated workflow supports recurrent high-Chl-a signal screening and field-monitoring prioritization while treating satellite-derived Chl-a as a screening-level optical indicator.",
            "",
            "### Methods Data-Period Paragraph",
            "",
            "The original 2003-2019 monthly Chl-a dataset was merged with annual GEE exports for 2020-2024. Column consistency, cell-ID agreement, duplicate rows, invalid values, monthly coverage, and key missing values were checked before analysis. Because three cells in the original dataset were absent from the 2020-2024 export, the primary analysis used the common-cell dataset, while an all-available dataset was retained for sensitivity assessment.",
            "",
            "### Results Numerical Summary",
            "",
            f"The merged valid dataset contained {int(qc['final_merged_valid_records']):,} cell-month records from {int(qc['merged_unique_cells'])} unique cells over 2003-2024. The primary common-cell dataset contained {int(qc['primary_records']):,} records from {int(qc['common_unique_cells'])} cells.",
            "",
            "### Discussion Sentence",
            "",
            "The 2003-2024 extension indicates that the monitoring framework remains applicable after adding recent GEE exports, although cell-set consistency and product-transition checks become important for reproducible long-term interpretation.",
            "",
            "### Limitations Sentence",
            "",
            "The 2020-2024 extension used ERA5 Hourly aggregation rather than the ERA5 Daily product used in the earlier dataset; therefore, meteorological predictors were evaluated with a transition check and sensitivity model, and ML outputs were interpreted only as exploratory associations.",
            "",
            "### Conclusions",
            "",
            "The updated 2003-2024 analysis confirms that long-term satellite-derived Chl-a records can support reproducible screening of seasonal rhythm types, recurrent high-Chl-a signals, and monitoring-priority cells across Fujian coastal bays. The common-cell strategy and ERA5 sensitivity check provide a more transparent basis for extending the manuscript, while interpretation remains limited to satellite-derived optical Chl-a signals rather than direct diagnosis of water-quality causes.",
            "",
        ]
    )
    (out / "reports" / "manuscript_update_notes_2003_2024.md").write_text("\n".join(lines), encoding="utf-8")
    (out / "manuscript_update_notes_2003_2024.md").write_text("\n".join(lines), encoding="utf-8")


def main() -> None:
    setup_style()
    data = load_all()
    fig1_data_availability(data)
    fig2_bay_climatology(data)
    fig3_regime_map(data)
    fig4_regime_signatures(data)
    fig5_anomaly_definitions(data)
    fig6_priority_map(data)
    fig7_priority_composition(data)
    fig8_ml_diagnostics(data)
    manuscript_update_notes(data)
    manifest = []
    for path in sorted((out_dir() / "figures").glob("*_2003_2024_topjournal.png")):
        manifest.append({"figure_png": path.name, "pdf": path.with_suffix(".pdf").name, "svg": path.with_suffix(".svg").name if path.with_suffix(".svg").exists() else ""})
    pd.DataFrame(manifest).to_csv(out_dir() / "figures" / "figure_manifest_2003_2024_topjournal.csv", index=False, encoding="utf-8-sig")
    print(f"[04] Saved {len(manifest)} PNG figure files")


if __name__ == "__main__":
    main()
