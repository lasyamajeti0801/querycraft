"""Public password-protected dashboard embed link generator (pending security review)."""
import hashlib
import secrets


def create_embed_token(dashboard_id: str, passcode: str) -> dict:
    return {
        "dashboard_id": dashboard_id,
        "embed_token": secrets.token_urlsafe(24),
        "passcode_hash": hashlib.sha256(passcode.encode("utf-8")).hexdigest(),
    }
