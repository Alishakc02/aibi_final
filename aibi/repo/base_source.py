from abc import ABC, abstractmethod

import polars as pl


class DataSource(ABC):
    @abstractmethod
    def load(self) -> pl.DataFrame: ...
