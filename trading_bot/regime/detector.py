"""Hidden Markov Model regime detection for market state classification."""

from dataclasses import dataclass
from typing import Optional

import numpy as np
import pandas as pd
from hmmlearn import hmm


@dataclass
class RegimeResult:
    """Regime classification result."""

    regimes: np.ndarray  # 0 = bear, 1 = range, 2 = bull (per bar)
    n_regimes: int = 3
    bull_prob: np.ndarray = None
    bear_prob: np.ndarray = None

    @property
    def current_regime(self) -> int:
        return int(self.regimes[-1]) if len(self.regimes) > 0 else 1

    @property
    def regime_counts(self) -> dict:
        counts = {}
        for r in range(self.n_regimes):
            counts[f"regime_{r}"] = int(np.sum(self.regimes == r))
        return counts


class HMMRegimeDetector:
    """Detect market regimes (bull/bear/range) using a Gaussian HMM.

    Features used:
      - Daily returns
      - 5-day rolling volatility
      - 20-day rolling return
      - Volume change
    """

    def __init__(self, n_regimes: int = 3, random_state: int = 42):
        self.n_regimes = n_regimes
        self.model = hmm.GaussianHMM(
            n_components=n_regimes,
            covariance_type="full",
            random_state=random_state,
            n_iter=500,
            tol=1e-4,
        )
        self._fitted = False

    def fit(self, df: pd.DataFrame) -> "HMMRegimeDetector":
        """Fit the HMM on the full dataset."""
        features = self._build_features(df)
        self.model.fit(features)
        self._fitted = True
        return self

    def predict(self, df: pd.DataFrame) -> RegimeResult:
        """Return regime labels (0, 1, 2) for each row of *df*.

        After prediction the regimes are mapped so that:
          regime 0 = lowest mean return (bear)
          regime 2 = highest mean return (bull)
          regime 1 = middle (range-bound)
        """
        if not self._fitted:
            self.fit(df)

        features = self._build_features(df)
        hidden = self.model.predict(features)

        # Map states by mean return so interpretation is consistent
        state_means = {}
        for s in range(self.n_regimes):
            mask = hidden == s
            if mask.sum() > 0:
                # Use the 20-day return feature (index 2)
                state_means[s] = float(np.mean(features[mask, 2]))
            else:
                state_means[s] = 0.0

        sorted_states = sorted(state_means, key=state_means.get)
        mapping = {sorted_states[0]: 0, sorted_states[1]: 1, sorted_states[2]: 2}
        regimes = np.array([mapping[s] for s in hidden])

        # Posterior probabilities
        post = self.model.predict_proba(features)
        bull_prob = post[:, sorted_states[2]] if len(sorted_states) > 2 else post[:, 0]
        bear_prob = post[:, sorted_states[0]]

        return RegimeResult(
            regimes=regimes,
            n_regimes=self.n_regimes,
            bull_prob=bull_prob,
            bear_prob=bear_prob,
        )

    # ------------------------------------------------------------------
    # Internal
    # ------------------------------------------------------------------

    def _build_features(self, df: pd.DataFrame) -> np.ndarray:
        """Build feature matrix from price DataFrame."""
        close = df["close"].values
        volume = df["volume"].values

        # Daily returns
        ret = np.diff(close, prepend=close[0]) / close[0]

        # 5-day rolling volatility (annualized)
        vol = pd.Series(ret).rolling(5).std().fillna(0).values * np.sqrt(252)

        # 20-day rolling return
        ret20 = np.full_like(ret, np.nan)
        for i in range(20, len(ret)):
            ret20[i] = (close[i] / close[i - 20]) - 1
        ret20 = np.nan_to_num(ret20)

        # Volume change
        vol_chg = np.diff(volume, prepend=volume[0]) / volume[0]
        vol_chg = np.nan_to_num(vol_chg)

        features = np.column_stack([ret, vol, ret20, vol_chg])
        features = np.nan_to_num(features)
        return features
