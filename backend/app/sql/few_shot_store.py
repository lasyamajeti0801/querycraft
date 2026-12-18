"""Few-shot golden SQL example store for prompt accuracy tuning (pending curation)."""
GOLDEN_EXAMPLES = [
    {"question": "Monthly revenue trend", "sql": "SELECT SUBSTR(order_date, 1, 7) AS month, SUM(revenue) FROM orders GROUP BY 1;"},
]
