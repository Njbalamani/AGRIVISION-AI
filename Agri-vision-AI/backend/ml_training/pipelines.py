import numpy as np
import pandas as pd
from sklearn.base import BaseEstimator, TransformerMixin


class CropFeatureEngineer(BaseEstimator, TransformerMixin):
    raw_features = ("N", "P", "K", "temperature", "humidity", "ph", "rainfall")

    def fit(self, X, y=None):
        self.feature_names_out_ = list(self.raw_features) + [
            "npk_total",
            "climate_index",
            "rainfall_per_temp",
            "n_to_p_ratio",
        ]
        return self

    def transform(self, X):
        frame = X.copy() if isinstance(X, pd.DataFrame) else pd.DataFrame(np.asarray(X), columns=list(self.raw_features))
        frame = frame.copy()
        for column in self.raw_features:
            frame[column] = pd.to_numeric(frame[column], errors="coerce")
        output = pd.DataFrame(index=frame.index)
        for column in self.raw_features:
            output[column] = frame[column]
        output["npk_total"] = frame["N"] + frame["P"] + frame["K"]
        output["climate_index"] = frame["temperature"] * frame["humidity"] / 100.0
        output["rainfall_per_temp"] = frame["rainfall"] / (frame["temperature"] + 1.0)
        output["n_to_p_ratio"] = frame["N"] / (frame["P"] + 1.0)
        return output

    def get_feature_names_out(self, input_features=None):
        return np.asarray(self.feature_names_out_, dtype=object)


class YieldFeatureEngineer(BaseEstimator, TransformerMixin):
    raw_features = (
        "crop",
        "year",
        "season",
        "state",
        "area",
        "fertilizer",
        "pesticide",
        "rainfall",
        "temperature",
        "humidity",
        "nitrogen",
        "phosphorus",
        "potassium",
        "soil_ph",
        "historical_yield",
    )
    categorical_features = ("crop", "season", "state")
    numeric_features = (
        "year",
        "area",
        "fertilizer",
        "pesticide",
        "rainfall",
        "temperature",
        "humidity",
        "nitrogen",
        "phosphorus",
        "potassium",
        "soil_ph",
        "historical_yield",
        "npk_total",
        "fertilizer_per_hectare",
        "pesticide_per_hectare",
        "rainfall_per_temp",
        "humidity_temp_index",
        "soil_ph_deviation",
    )

    def fit(self, X, y=None):
        self.feature_names_out_ = list(self.categorical_features) + list(self.numeric_features)
        return self

    def transform(self, X):
        frame = X.copy() if isinstance(X, pd.DataFrame) else pd.DataFrame(np.asarray(X), columns=list(self.raw_features))
        frame = frame.copy()
        for column in self.categorical_features:
            frame[column] = frame[column].fillna("Unknown").astype(str).str.strip()
        for column in self.numeric_features:
            if column in frame.columns:
                frame[column] = pd.to_numeric(frame[column], errors="coerce")
        output = pd.DataFrame(index=frame.index)
        for column in self.categorical_features:
            output[column] = frame[column]
        for column in self.numeric_features:
            output[column] = frame[column] if column in frame.columns else np.nan
        numeric = {column: pd.to_numeric(frame[column], errors="coerce") for column in ("area", "fertilizer", "pesticide", "rainfall", "temperature", "humidity", "nitrogen", "phosphorus", "potassium", "soil_ph")}
        output["npk_total"] = numeric["nitrogen"] + numeric["phosphorus"] + numeric["potassium"]
        output["fertilizer_per_hectare"] = numeric["fertilizer"] / (numeric["area"] + 1.0)
        output["pesticide_per_hectare"] = numeric["pesticide"] / (numeric["area"] + 1.0)
        output["rainfall_per_temp"] = numeric["rainfall"] / (numeric["temperature"] + 1.0)
        output["humidity_temp_index"] = numeric["temperature"] * numeric["humidity"] / 100.0
        output["soil_ph_deviation"] = (numeric["soil_ph"] - 6.5).abs()
        return output

    def get_feature_names_out(self, input_features=None):
        return np.asarray(self.feature_names_out_, dtype=object)
