"""Abstract base class for trading strategies."""

from abc import ABC, abstractmethod
from typing import List

import pandas as pd

from ..core.engine import Signal, Trade


class BaseStrategy(ABC):
    """A strategy receives the full history up to the current bar and
    returns a list of new signals to execute."""

    def __init__(self, params: dict | None = None):
        self.params = params or {}

    @abstractmethod
    def next(self, df: pd.DataFrame, i: int, open_trades: List[Trade]) -> List[Signal]:
        """Called on each bar *i* of *df*.

        Parameters
        ----------
        df : pd.DataFrame
            Full DataFrame up to and including the current bar.
        i : int
            Index of the current bar (row in *df*).
        open_trades : List[Trade]
            Trades that are currently open (not yet closed).

        Returns
        -------
        List[Signal]
            New signals for this bar (usually 0 or 1).
        """
        ...
