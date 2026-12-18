import re
from dataclasses import dataclass, field


@dataclass
class NLInterpretation:
    intent: str  # aggregation | ranking | trend | comparison | lookup | clarification_needed
    metrics: list[str] = field(default_factory=list)
    dimensions: list[str] = field(default_factory=list)
    time_filter: str = ""
    limit: int | None = None
    ambiguous: bool = False
    clarification_question: str = ""


def interpret_natural_language(question: str, available_tables: list[str]) -> NLInterpretation:
    """Classify analytical intent, extract metrics/limits, and flag ambiguous questions."""
    q = question.strip().lower()

    # Ambiguity check for underspecified prompts
    vague_terms = {"show data", "show me", "analyze", "report", "help", "stuff", "things", "something"}
    words = re.findall(r"[a-z0-9_]+", q)
    if len(words) <= 2 and (q in vague_terms or not any(t.lower() in q for t in available_tables)):
        return NLInterpretation(
            intent="clarification_needed",
            ambiguous=True,
            clarification_question=(
                "Could you specify which metric or table you would like to analyze "
                f"(e.g., {', '.join(available_tables[:3]) or 'orders, revenue'})?"
            ),
        )

    # Limit extraction ("top 5", "top 10", "first 20")
    limit = None
    m_top = re.search(r"\b(?:top|bottom|first|limit)\s+(\d+)\b", q)
    if m_top:
        limit = min(int(m_top.group(1)), 1000)

    # Time filter extraction
    time_filter = ""
    for phrase in ("last 7 days", "last 30 days", "this month", "last month", "this year", "last year", "by month", "monthly"):
        if phrase in q:
            time_filter = phrase
            break

    # Intent classification
    if any(k in q for k in ("trend", "over time", "monthly", "daily", "weekly", "growth")):
        intent = "trend"
    elif any(k in q for k in ("top ", "rank", "highest", "lowest", "best", "worst")):
        intent = "ranking"
    elif any(k in q for k in ("compare", "versus", "vs", "difference", "yoy", "mom")):
        intent = "comparison"
    elif any(k in q for k in ("total", "sum", "average", "avg", "count", "how many", "revenue")):
        intent = "aggregation"
    else:
        intent = "lookup"

    metrics = [w for w in ("revenue", "amount", "sales", "price", "count", "total", "profit", "orders") if w in q]
    dimensions = [w for w in ("region", "category", "country", "department", "customer", "product", "status", "month") if w in q]

    return NLInterpretation(
        intent=intent,
        metrics=metrics,
        dimensions=dimensions,
        time_filter=time_filter,
        limit=limit,
        ambiguous=False,
    )
