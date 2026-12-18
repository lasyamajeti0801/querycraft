"""Multi-turn conversation regression evaluation harness (pending golden benchmark dataset)."""
from app.ai.nlp_engine import interpret_natural_language


def test_multiturn_followup_intents():
    cases = [
        ("Show monthly revenue trend", "trend"),
        ("Top 10 products by sales", "ranking"),
        ("Compare Q1 vs Q2 profit", "comparison"),
    ]
    for q, expected in cases:
        res = interpret_natural_language(q, ["sales", "products"])
        assert res.intent == expected
