"""Headless API key generator for programmatic BI integrations (pending key rotation UI)."""
import hashlib
import secrets


def generate_api_key() -> tuple[str, str]:
    raw = f"qc_live_{secrets.token_urlsafe(24)}"
    digest = hashlib.sha256(raw.encode("utf-8")).hexdigest()
    return raw, digest
