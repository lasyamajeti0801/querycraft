"""Semantic business glossary and metric synonym dictionary (pending domain curation)."""
DEFAULT_METRIC_SYNONYMS = {
    "arr": "annual_recurring_revenue",
    "mrr": "monthly_recurring_revenue",
    "aov": "average_order_value",
    "gmv": "gross_merchandise_value",
}


def expand_business_terms(question: str) -> str:
    tokens = question.split()
    return " ".join(DEFAULT_METRIC_SYNONYMS.get(t.lower(), t) for t in tokens)
