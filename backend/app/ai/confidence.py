from app.ai.nlp_engine import NLInterpretation
from app.ai.schema_linker import LinkedSchema


def compute_query_confidence(interpretation: NLInterpretation, linked: LinkedSchema, sql_valid: bool) -> dict:
    """Compute interpretable 0-1 confidence score and qualitative tier."""
    if interpretation.ambiguous:
        return {"score": 0.25, "tier": "low", "reason": "Ambiguous prompt requires clarification"}

    score = 0.45
    score += min(0.30, linked.score * 0.30)
    if interpretation.metrics:
        score += 0.10
    if sql_valid:
        score += 0.15

    bounded = round(min(0.99, max(0.1, score)), 2)
    tier = "high" if bounded >= 0.8 else "medium" if bounded >= 0.6 else "low"
    return {"score": bounded, "tier": tier, "reason": "Based on schema match, intent clarity, and SQL validation"}


def generate_suggested_questions(schema_tables: list[dict]) -> list[str]:
    """Generate contextual starter/follow-up analytics questions from discovered schema."""
    if not schema_tables:
        return [
            "Show total revenue by region",
            "What are the top 5 products by sales?",
            "Show monthly growth trend over the past year",
        ]

    suggestions: list[str] = []
    for table in schema_tables[:3]:
        t_name = table["name"]
        cols = [c["name"] for c in table.get("columns", [])]
        suggestions.append(f"Show row count and summary of {t_name}")
        numeric_cols = [c["name"] for c in table.get("columns", []) if any(k in c["type"].lower() for k in ("int", "real", "float", "num", "dec"))]
        dim_cols = [c["name"] for c in table.get("columns", []) if c["name"] not in numeric_cols and c["name"] != "id"]
        if numeric_cols and dim_cols:
            suggestions.append(f"Show total {numeric_cols[0]} by {dim_cols[0]} from {t_name}")
            suggestions.append(f"Top 5 {dim_cols[0]} ranked by {numeric_cols[0]} in {t_name}")
        elif cols:
            suggestions.append(f"List top 10 records from {t_name}")
    return suggestions[:6]
