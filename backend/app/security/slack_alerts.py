"""Slack webhook notifier for high-severity blocked SQL attempts (pending webhook secret config)."""
import httpx


async def send_security_slack_alert(webhook_url: str, workspace_id: str, reason: str) -> bool:
    if not webhook_url:
        return False
    async with httpx.AsyncClient(timeout=5) as client:
        resp = await client.post(webhook_url, json={"text": f"[QueryCraft Security] Workspace {workspace_id}: {reason}"})
        return resp.status_code < 300
