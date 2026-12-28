"""Features, models and metrics shared by the modeling scripts."""
import lightgbm as lgb
import numpy as np
import pandas as pd
from sklearn.compose import make_column_transformer
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import average_precision_score
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import FunctionTransformer, OneHotEncoder, StandardScaler

HISTORY = ["ev_lag1", "ev_sum_4", "ev_hist_rate", "quarters_since_event"]
SKEWED = ["area_km2", "fires_lag1", "fires_sum_4", "fires_same_q_last_yr", "extent_2000_ha", "forest_loss_ha"]
SHARES = ["forest_loss_share", "forest_remaining_share", "forest_cover_2000_share", "pa_share", "pa_band_share"]
ENVIRONMENT = SKEWED + SHARES + ["is_city", "quarter_of_year"]
FEATURES = HISTORY + ENVIRONMENT
FOLDS = range(2019, 2024)   # validation years; each model trains on all earlier years
TEST_START = 2024
LGB = dict(objective="binary", learning_rate=0.03, min_child_samples=50, subsample=0.8, subsample_freq=1,
           colsample_bytree=0.8, reg_lambda=1.0, verbose=-1, seed=0, deterministic=True, force_row_wise=True)
CONFIGS = {"logit": None, "lgbm_7x100": (7, 100), "lgbm_7x300": (7, 300),
           "lgbm_15x100": (15, 100), "lgbm_15x300": (15, 300)}


def load_panel() -> pd.DataFrame:
    return pd.read_parquet("data/processed/panel.parquet")


def fit(config: str, train: pd.DataFrame, feats: list):
    """Fit one configuration and return (model, function giving probabilities)."""
    if config == "logit":
        def pick(names):
            return [f for f in names if f in feats]
        log = make_pipeline(SimpleImputer(strategy="median"), FunctionTransformer(np.log1p), StandardScaler())
        plain = make_pipeline(SimpleImputer(strategy="median"), StandardScaler())
        prep = make_column_transformer((log, pick(SKEWED)), (plain, pick(HISTORY + SHARES + ["is_city"])),
                                       (OneHotEncoder(handle_unknown="ignore"), pick(["quarter_of_year"])))
        model = make_pipeline(prep, LogisticRegression(C=0.5, max_iter=5000)).fit(train[feats], train["y"])
        return model, lambda d: model.predict_proba(d[feats])[:, 1]
    leaves, rounds = CONFIGS[config]
    model = lgb.train({**LGB, "num_leaves": leaves}, lgb.Dataset(train[feats], train["y"]), num_boost_round=rounds)
    return model, lambda d: model.predict(d[feats])


def recall_at_k(df: pd.DataFrame, score: str, k: int) -> float:
    """Share of event regencies caught by watching the k highest scores each quarter.

    Regencies tied at the cutoff share the remaining places, so ties give neither luck nor penalty.
    """
    caught = 0.0
    for _, g in df.groupby("quarter"):
        cut = g[score].nlargest(k).iloc[-1]
        above, tied = g[score] > cut, g[score] == cut
        caught += g.loc[above, "y"].sum() + g.loc[tied, "y"].sum() * (k - above.sum()) / tied.sum()
    return caught / df["y"].sum()


def metrics(df: pd.DataFrame, score: str) -> dict:
    return {"pr_auc": average_precision_score(df["y"], df[score]), "recall_at_10": recall_at_k(df, score, 10),
            "recall_at_20": recall_at_k(df, score, 20)}


def bootstrap(df: pd.DataFrame, model: str, baseline: str, n=2000, seed=0) -> dict:
    """95% intervals from resampling whole regencies, for both PR-AUCs and their difference."""
    rng = np.random.default_rng(seed)
    groups = [g.index.to_numpy() for _, g in df.reset_index(drop=True).groupby("GID_2")]
    y, a, b = (df[c].to_numpy() for c in ("y", model, baseline))
    rows = []
    for _ in range(n):
        idx = np.concatenate([groups[i] for i in rng.integers(0, len(groups), len(groups))])
        if y[idx].any():
            pa, pb = average_precision_score(y[idx], a[idx]), average_precision_score(y[idx], b[idx])
            rows.append((pa, pb, pa - pb))
    lo, hi = np.percentile(rows, [2.5, 97.5], axis=0).round(4)
    return {name: [float(lo[i]), float(hi[i])] for i, name in enumerate(["model", "baseline", "difference"])}
