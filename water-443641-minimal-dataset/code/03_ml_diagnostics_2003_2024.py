from __future__ import annotations

from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from sklearn.base import clone
from sklearn.calibration import calibration_curve
from sklearn.ensemble import HistGradientBoostingClassifier, RandomForestClassifier
from sklearn.impute import SimpleImputer
from sklearn.inspection import permutation_importance
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import average_precision_score, brier_score_loss, confusion_matrix, roc_auc_score
from sklearn.model_selection import LeaveOneGroupOut, train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.utils.class_weight import compute_sample_weight


RANDOM_SEED = 42
PREDICTORS = [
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
    "month",
    "year",
]
METEO_TRANSITION_VARS = ["air_temp_c", "u10_ms", "v10_ms", "wind_speed_ms"]
NO_METEO_REMOVE = ["air_temp_c", "u10_ms", "v10_ms", "wind_speed_ms"]


def root_dir() -> Path:
    return Path(__file__).resolve().parent


def out_dir() -> Path:
    out = root_dir() / "output_2003_2024_topjournal"
    for sub in ["data", "tables", "reports", "figures", "models"]:
        (out / sub).mkdir(parents=True, exist_ok=True)
    return out


def setup_style() -> None:
    plt.rcParams.update(
        {
            "font.family": "DejaVu Sans",
            "font.size": 9,
            "axes.linewidth": 0.8,
            "axes.spines.top": False,
            "axes.spines.right": False,
            "figure.facecolor": "white",
            "axes.facecolor": "white",
            "savefig.facecolor": "white",
        }
    )


def load_labels() -> pd.DataFrame:
    path = out_dir() / "tables" / "chla_anomaly_labels_2003_2024.csv"
    df = pd.read_csv(path)
    df["date"] = pd.to_datetime(df["date"], errors="coerce")
    df["year"] = pd.to_numeric(df["year"], errors="coerce").astype(int)
    df["month"] = pd.to_numeric(df["month"], errors="coerce").astype(int)
    return df


def era5_transition_check(df: pd.DataFrame) -> bool:
    setup_style()
    out = out_dir()
    yearly = (
        df.groupby(["year"], dropna=False)[METEO_TRANSITION_VARS]
        .agg(["mean", "median", "std", "count"])
        .reset_index()
    )
    yearly.columns = ["_".join([str(x) for x in col if str(x)]) for col in yearly.columns]
    monthly = (
        df.groupby(["year", "month"], dropna=False)[METEO_TRANSITION_VARS]
        .agg(["mean", "median", "std", "count"])
        .reset_index()
    )
    monthly.columns = ["_".join([str(x) for x in col if str(x)]) for col in monthly.columns]
    yearly["table"] = "yearly"
    monthly["table"] = "monthly"
    combined = pd.concat([yearly, monthly], ignore_index=True, sort=False)

    annual_mean = df.groupby("year")[METEO_TRANSITION_VARS].mean().sort_index()
    rows = []
    for var in METEO_TRANSITION_VARS:
        diffs = annual_mean[var].diff().loc[:2019].dropna()
        sd = diffs.std(ddof=1)
        break_diff = annual_mean.loc[2020, var] - annual_mean.loc[2019, var] if {2019, 2020}.issubset(annual_mean.index) else np.nan
        z = abs(break_diff) / sd if pd.notna(sd) and sd > 0 else np.nan
        rows.append({"variable": var, "diff_2020_minus_2019": break_diff, "sd_annual_diff_pre2020": sd, "break_zscore": z})
    break_df = pd.DataFrame(rows)
    strong = bool((break_df["break_zscore"] > 2.5).any())
    break_df["table"] = "break_assessment"
    full = pd.concat([combined, break_df], ignore_index=True, sort=False)
    full.to_csv(out / "tables" / "era5_transition_check_2003_2024.csv", index=False, encoding="utf-8-sig")
    full.to_csv(out / "era5_transition_check_2003_2024.csv", index=False, encoding="utf-8-sig")

    fig, axes = plt.subplots(2, 2, figsize=(10.5, 6.4), sharex=True)
    for ax, var in zip(axes.flat, METEO_TRANSITION_VARS):
        sub = annual_mean.loc[2016:2024, var]
        ax.plot(sub.index, sub.values, color="#4E79A7", marker="o", linewidth=1.6)
        ax.axvline(2019.5, color="#D55E00", linestyle="--", linewidth=1.0)
        ax.set_title(var)
        ax.set_xlabel("Year")
        ax.set_ylabel("Annual mean")
        ax.grid(axis="y", color="#E6E6E6", linewidth=0.6)
    fig.suptitle("ERA5 transition check around 2019-2020", y=0.99, fontsize=11)
    fig.tight_layout()
    fig.savefig(out / "figures" / "era5_transition_check_2003_2024.png", dpi=600, bbox_inches="tight")
    fig.savefig(out / "figures" / "era5_transition_check_2003_2024.pdf", bbox_inches="tight")
    fig.savefig(out / "era5_transition_check_2003_2024.png", dpi=600, bbox_inches="tight")
    fig.savefig(out / "era5_transition_check_2003_2024.pdf", bbox_inches="tight")
    plt.close(fig)

    lines = ["# ERA5 Transition Assessment, 2003-2024", "", break_df.to_string(index=False), ""]
    if strong:
        lines.append("Assessment: at least one meteorological predictor shows a visible 2019-2020 break by the simple annual-difference screen. Machine-learning diagnostics are therefore also run without the ERA5 transition variables.")
    else:
        lines.append("Assessment: the simple annual-difference screen does not indicate a strong 2019-2020 discontinuity. Chl-a phenology and anomaly analyses are unchanged, and the main ML run keeps the meteorological predictors.")
    (out / "reports" / "era5_transition_assessment_2003_2024.md").write_text("\n".join(lines), encoding="utf-8")
    return strong


def models() -> dict[str, object]:
    return {
        "Logistic Regression": Pipeline(
            [
                ("imputer", SimpleImputer(strategy="median")),
                ("scaler", StandardScaler()),
                ("model", LogisticRegression(max_iter=3000, class_weight="balanced", random_state=RANDOM_SEED)),
            ]
        ),
        "Random Forest": Pipeline(
            [
                ("imputer", SimpleImputer(strategy="median")),
                (
                    "model",
                    RandomForestClassifier(
                        n_estimators=500,
                        min_samples_leaf=5,
                        class_weight="balanced_subsample",
                        random_state=RANDOM_SEED,
                        n_jobs=-1,
                    ),
                ),
            ]
        ),
        "HistGradientBoosting": Pipeline(
            [
                ("imputer", SimpleImputer(strategy="median")),
                ("model", HistGradientBoostingClassifier(max_iter=350, learning_rate=0.04, l2_regularization=0.1, random_state=RANDOM_SEED)),
            ]
        ),
    }


def proba(model: object, X: pd.DataFrame) -> np.ndarray:
    if hasattr(model, "predict_proba"):
        return np.asarray(model.predict_proba(X))[:, 1]
    return np.asarray(model.decision_function(X), dtype=float)


def metric_row(y_true: np.ndarray, y_score: np.ndarray, threshold: float = 0.5) -> dict[str, float]:
    y_true = np.asarray(y_true, dtype=int)
    y_score = np.asarray(y_score, dtype=float)
    ok = np.isfinite(y_score)
    y_true = y_true[ok]
    y_score = y_score[ok]
    y_pred = (y_score >= threshold).astype(int)
    if len(y_true) == 0 or len(np.unique(y_true)) < 2:
        return {"n": len(y_true), "prevalence": float(np.mean(y_true)) if len(y_true) else np.nan, "roc_auc": np.nan, "pr_auc": np.nan, "brier": np.nan, "threshold": threshold}
    tn, fp, fn, tp = confusion_matrix(y_true, y_pred, labels=[0, 1]).ravel()
    return {
        "n": int(len(y_true)),
        "prevalence": float(np.mean(y_true)),
        "roc_auc": float(roc_auc_score(y_true, y_score)),
        "pr_auc": float(average_precision_score(y_true, y_score)),
        "brier": float(brier_score_loss(y_true, y_score)),
        "threshold": threshold,
        "tn": int(tn),
        "fp": int(fp),
        "fn": int(fn),
        "tp": int(tp),
    }


def fit_with_optional_weights(model: object, X: pd.DataFrame, y: pd.Series) -> object:
    fitted = clone(model)
    if "HistGradientBoosting" in str(fitted):
        weights = compute_sample_weight(class_weight="balanced", y=y)
        try:
            fitted.fit(X, y, model__sample_weight=weights)
            return fitted
        except Exception:
            pass
    fitted.fit(X, y)
    return fitted


def append_predictions(rows: list[dict], meta: pd.DataFrame, idx: np.ndarray, validation: str, model_name: str, fold: str, y_true: pd.Series, y_score: np.ndarray) -> None:
    for local_i, row_i in enumerate(idx):
        rows.append(
            {
                "validation": validation,
                "model": model_name,
                "fold": fold,
                "row_index": int(row_i),
                "cell_id": meta.iloc[row_i]["cell_id"],
                "bay_id": meta.iloc[row_i]["bay_id"],
                "year": int(meta.iloc[row_i]["year"]),
                "month": int(meta.iloc[row_i]["month"]),
                "y_true": int(np.asarray(y_true)[local_i]),
                "y_score": float(np.asarray(y_score)[local_i]),
                "y_pred_0_5": int(float(np.asarray(y_score)[local_i]) >= 0.5),
            }
        )


def run_ml(df: pd.DataFrame, predictors: list[str], run_label: str = "main") -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    work = df.loc[df["high_anomaly_baymonth"].notna()].copy().reset_index(drop=True)
    y = work["high_anomaly_baymonth"].astype(int)
    X = work[predictors].copy()
    meta = work[["cell_id", "bay_id", "year", "month"]].copy()
    model_specs = models()
    pred_rows = []

    train_idx, test_idx = train_test_split(np.arange(len(work)), test_size=0.2, random_state=RANDOM_SEED, stratify=y)
    for name, spec in model_specs.items():
        fit = fit_with_optional_weights(spec, X.iloc[train_idx], y.iloc[train_idx])
        score = proba(fit, X.iloc[test_idx])
        append_predictions(pred_rows, meta, test_idx, "stratified_random_split", name, "test", y.iloc[test_idx], score)

    logo = LeaveOneGroupOut()
    groups = work["bay_id"].astype(str).to_numpy()
    for fold_no, (train, test) in enumerate(logo.split(X, y, groups), start=1):
        for name, spec in model_specs.items():
            fit = fit_with_optional_weights(spec, X.iloc[train], y.iloc[train])
            score = proba(fit, X.iloc[test])
            append_predictions(pred_rows, meta, test, "bay_grouped_leave_one_bay_out", name, f"fold_{fold_no}", y.iloc[test], score)

    train = np.where(work["year"] <= 2019)[0]
    test = np.where(work["year"] >= 2020)[0]
    for name, spec in model_specs.items():
        fit = fit_with_optional_weights(spec, X.iloc[train], y.iloc[train])
        score = proba(fit, X.iloc[test])
        append_predictions(pred_rows, meta, test, "temporal_holdout_2020_2024", name, "test", y.iloc[test], score)

    pred = pd.DataFrame(pred_rows)
    perf_rows = []
    for (validation, model_name), group in pred.groupby(["validation", "model"], sort=True):
        row = {"run": run_label, "validation": validation, "model": model_name}
        row.update(metric_row(group["y_true"], group["y_score"]))
        perf_rows.append(row)
    performance = pd.DataFrame(perf_rows)

    cal_rows = []
    for (validation, model_name), group in pred.groupby(["validation", "model"], sort=True):
        if group["y_true"].nunique() < 2:
            continue
        frac, mean_pred = calibration_curve(group["y_true"], group["y_score"], n_bins=8, strategy="quantile")
        for i, (mp, fr) in enumerate(zip(mean_pred, frac), start=1):
            cal_rows.append({"run": run_label, "validation": validation, "model": model_name, "bin": i, "mean_predicted": mp, "observed_frequency": fr})
    calibration = pd.DataFrame(cal_rows)

    conf_rows = []
    for (validation, model_name), group in pred.groupby(["validation", "model"], sort=True):
        y_true = group["y_true"].astype(int).to_numpy()
        y_pred = group["y_pred_0_5"].astype(int).to_numpy()
        tn, fp, fn, tp = confusion_matrix(y_true, y_pred, labels=[0, 1]).ravel()
        conf_rows.append({"run": run_label, "validation": validation, "model": model_name, "threshold": 0.5, "tn": tn, "fp": fp, "fn": fn, "tp": tp})
    confusion = pd.DataFrame(conf_rows)

    best = performance.loc[performance["validation"].eq("temporal_holdout_2020_2024")].sort_values("roc_auc", ascending=False).iloc[0]
    best_name = str(best["model"])
    best_model = fit_with_optional_weights(model_specs[best_name], X.iloc[train], y.iloc[train])
    perm = permutation_importance(best_model, X.iloc[test], y.iloc[test], scoring="roc_auc", n_repeats=15, random_state=RANDOM_SEED, n_jobs=-1)
    importance = pd.DataFrame(
        {
            "run": run_label,
            "validation": "temporal_holdout_2020_2024",
            "model": best_name,
            "feature": predictors,
            "importance_mean": perm.importances_mean,
            "importance_sd": perm.importances_std,
        }
    ).sort_values("importance_mean", ascending=False)
    return performance, calibration, confusion, importance, pred


def main() -> None:
    print("[03] Loading anomaly labels")
    df = load_labels()
    strong_break = era5_transition_check(df)
    predictors = [col for col in PREDICTORS if col in df.columns]
    print(f"[03] Predictors: {predictors}")
    perf, cal, conf, imp, pred = run_ml(df, predictors, run_label="main_with_meteo")

    out = out_dir()
    perf.to_csv(out / "tables" / "ml_performance_2003_2024.csv", index=False, encoding="utf-8-sig")
    perf.to_csv(out / "ml_performance_2003_2024.csv", index=False, encoding="utf-8-sig")
    cal.to_csv(out / "tables" / "ml_calibration_2003_2024.csv", index=False, encoding="utf-8-sig")
    cal.to_csv(out / "ml_calibration_2003_2024.csv", index=False, encoding="utf-8-sig")
    conf.to_csv(out / "tables" / "ml_confusion_matrix_2003_2024.csv", index=False, encoding="utf-8-sig")
    imp.to_csv(out / "tables" / "ml_permutation_importance_2003_2024.csv", index=False, encoding="utf-8-sig")
    imp.to_csv(out / "ml_permutation_importance_2003_2024.csv", index=False, encoding="utf-8-sig")
    pred.to_csv(out / "tables" / "ml_predictions_2003_2024.csv", index=False, encoding="utf-8-sig")

    sens_note = "No strong ERA5 transition break was flagged; no-meteo sensitivity was not required."
    if strong_break:
        no_meteo = [col for col in predictors if col not in NO_METEO_REMOVE]
        sens_perf, sens_cal, sens_conf, sens_imp, sens_pred = run_ml(df, no_meteo, run_label="sensitivity_no_meteo")
        sens_perf.to_csv(out / "tables" / "ml_sensitivity_no_meteo_2003_2024.csv", index=False, encoding="utf-8-sig")
        sens_perf.to_csv(out / "ml_sensitivity_no_meteo_2003_2024.csv", index=False, encoding="utf-8-sig")
        sens_note = "A strong ERA5 transition break was flagged; no-meteo sensitivity performance was saved."
    else:
        pd.DataFrame([{"note": sens_note}]).to_csv(out / "tables" / "ml_sensitivity_no_meteo_2003_2024.csv", index=False, encoding="utf-8-sig")

    best = perf.loc[perf["validation"].eq("temporal_holdout_2020_2024")].sort_values("roc_auc", ascending=False).iloc[0]
    report = [
        "# Exploratory ML Diagnostics, 2003-2024",
        "",
        "- Response: `high_anomaly_baymonth` based on bay-month P90.",
        f"- Predictors: {', '.join(predictors)}.",
        "- Excluded leakage variables: cell_id, bay_id, bay_name, bay_name_cn, lon, lat, .geo, chl_a_geo_mean, and anomaly labels.",
        "- Validation schemes: stratified random split, leave-one-bay-out validation, and temporal holdout with 2020-2024 as test years.",
        f"- Best temporal-holdout model: {best['model']} (ROC-AUC={best['roc_auc']:.3f}, PR-AUC={best['pr_auc']:.3f}, Brier={best['brier']:.3f}).",
        f"- ERA5 sensitivity: {sens_note}",
        "",
        "Interpretation: these models are exploratory association diagnostics. They are not causal inference and not operational forecasts.",
        "",
    ]
    (out / "reports" / "ml_diagnostics_report_2003_2024.md").write_text("\n".join(report), encoding="utf-8")
    print(f"[03] Best temporal holdout model: {best['model']} ROC-AUC={best['roc_auc']:.3f}")


if __name__ == "__main__":
    main()
