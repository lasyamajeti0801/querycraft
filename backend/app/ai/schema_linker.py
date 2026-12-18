import re
from dataclasses import dataclass
from typing import Any


@dataclass
class LinkedSchema:
    tables: list[dict[str, Any]]
    matched_tables: list[str]
    matched_columns: list[str]
    score: float


def link_schema_to_question(question: str, schema_tables: list[dict[str, Any]]) -> LinkedSchema:
    """Identify the most relevant tables and columns for a natural language question."""
    tokens = set(re.findall(r"[a-z0-9_]+", question.lower()))
    scored_tables: list[tuple[float, dict[str, Any], list[str]]] = []

    for table in schema_tables:
        t_name = str(table["name"]).lower()
        t_score = 0.0
        matched_cols: list[str] = []

        if t_name in tokens or t_name.rstrip("s") in tokens:
            t_score += 3.0
        for tok in tokens:
            if len(tok) > 2 and tok in t_name:
                t_score += 1.5

        for col in table.get("columns", []):
            c_name = str(col["name"]).lower()
            if c_name in tokens:
                t_score += 2.0
                matched_cols.append(col["name"])
            else:
                for tok in tokens:
                    if len(tok) > 2 and tok in c_name:
                        t_score += 1.0
                        matched_cols.append(col["name"])
                        break

        if t_score > 0:
            scored_tables.append((t_score, table, matched_cols))

    if not scored_tables and schema_tables:
        # Fallback to first table(s) when schema exists but tokens are indirect
        first = schema_tables[0]
        return LinkedSchema(
            tables=schema_tables[:3],
            matched_tables=[first["name"]],
            matched_columns=[c["name"] for c in first.get("columns", [])[:5]],
            score=0.4,
        )

    scored_tables.sort(key=lambda x: x[0], reverse=True)
    selected = scored_tables[:3]
    all_cols: list[str] = []
    for _, _, cols in selected:
        all_cols.extend(cols)

    top_score = min(1.0, selected[0][0] / 6.0) if selected else 0.0
    return LinkedSchema(
        tables=[t for _, t, _ in selected],
        matched_tables=[t["name"] for _, t, _ in selected],
        matched_columns=list(dict.fromkeys(all_cols)),
        score=round(top_score, 2),
    )
