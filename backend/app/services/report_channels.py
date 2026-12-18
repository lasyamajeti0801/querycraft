"""Slack and Microsoft Teams scheduled report delivery adapters (pending webhook secrets)."""
def format_teams_report_card(report_name: str, summary: str) -> dict:
    return {"@type": "MessageCard", "title": f"QueryCraft: {report_name}", "text": summary}
