"""Login device fingerprint hashing and new-device alert hooks (pending review)."""
import hashlib
from typing import Optional


def compute_device_fingerprint(ip_address: Optional[str], user_agent: Optional[str]) -> str:
    raw = f"{ip_address or 'unknown'}|{user_agent or 'unknown'}"
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()[:24]
