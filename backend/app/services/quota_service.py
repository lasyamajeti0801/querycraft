"""Workspace usage quota policy evaluator (pending billing tier thresholds)."""
from dataclasses import dataclass


@dataclass
class QuotaPolicy:
    max_datasources: int = 25
    max_monthly_queries: int = 50000
    max_ai_tokens_per_day: int = 500000


def check_quota(current_count: int, limit: int) -> bool:
    return current_count < limit
