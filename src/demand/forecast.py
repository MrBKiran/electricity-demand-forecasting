"""Two copy rules and one pooled boosted-tree model that covers all 24 horizons."""
from sklearn.ensemble import HistGradientBoostingRegressor

from . import features

SEED = 42
METHODS = ["same hour yesterday", "same hour last week", "boosted trees"]


def fit(table):
    known = table.dropna(subset=["actual"])
    model = HistGradientBoostingRegressor(loss="absolute_error", max_iter=400, learning_rate=0.05,
                                          max_leaf_nodes=31, random_state=SEED)
    return model.fit(known[features.COLUMNS], known["actual"])


def predict(model, table):
    # a copy rule with no value to copy falls back to the recent mean for that hour
    return table.assign(**{
        METHODS[0]: table["lag_24"].fillna(table["same_hour_mean_7d"]),
        METHODS[1]: table["lag_168"].fillna(table["same_hour_mean_7d"]),
        METHODS[2]: model.predict(table[features.COLUMNS])})
