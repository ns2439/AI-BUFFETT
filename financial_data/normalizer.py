"""Interfaces for converting provider-specific facts into shared records."""

from typing import Mapping, Protocol

from .base import FinancialDataRecord


class NormalizationError(ValueError):
    """Raised when source data cannot be mapped without inventing facts."""


class FinancialDataNormalizer(Protocol):
    def normalize(
        self, raw_record: Mapping[str, object]
    ) -> FinancialDataRecord:
        """Return one normalized record or raise when required facts are unclear."""
