from typing import Any, Optional


def infer_join_relationship(tables: list[dict[str, Any]]) -> Optional[tuple[str, str, str, str]]:
    """Detect a foreign-key style join key between the first two linked tables."""
    if len(tables) < 2:
        return None
    t1, t2 = tables[0], tables[1]
    t1_cols = {c["name"].lower(): c["name"] for c in t1.get("columns", [])}
    t2_cols = {c["name"].lower(): c["name"] for c in t2.get("columns", [])}

    # Check shared id columns (e.g. customer_id in orders -> id in customers)
    t2_singular = t2["name"].lower().rstrip("s")
    fk_candidate = f"{t2_singular}_id"
    if fk_candidate in t1_cols and "id" in t2_cols:
        return (t1["name"], t1_cols[fk_candidate], t2["name"], t2_cols["id"])

    t1_singular = t1["name"].lower().rstrip("s")
    fk_rev = f"{t1_singular}_id"
    if fk_rev in t2_cols and "id" in t1_cols:
        return (t2["name"], t2_cols[fk_rev], t1["name"], t1_cols["id"])

    common = set(t1_cols.keys()) & set(t2_cols.keys())
    common.discard("created_at")
    common.discard("updated_at")
    if common:
        k = sorted(common)[0]
        return (t1["name"], t1_cols[k], t2["name"], t2_cols[k])
    return None


def pick_columns_by_role(table: dict[str, Any]) -> tuple[list[str], list[str], list[str]]:
    """Classify table columns into numeric metrics, date/time columns, and categorical dimensions."""
    numeric, dates, dims = [], [], []
    for col in table.get("columns", []):
        cname = col["name"]
        ctype = col.get("type", "").lower()
        if any(k in ctype for k in ("int", "real", "float", "num", "dec", "double")) and not cname.lower().endswith("id"):
            numeric.append(cname)
        elif any(k in ctype for k in ("date", "time", "timestamp")) or any(
            k in cname.lower() for k in ("date", "created_at", "month", "year")
        ):
            dates.append(cname)
        elif cname.lower() != "id":
            dims.append(cname)
    return numeric, dates, dims
