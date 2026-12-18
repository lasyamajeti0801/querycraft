"""WebAuthn / FIDO2 Passkey registration scaffolding (pending security review)."""
import secrets
from pydantic import BaseModel


class PasskeyRegistrationChallenge(BaseModel):
    challenge: str
    rp_id: str = "querycraft.local"
    rp_name: str = "QueryCraft Enterprise"


def create_registration_challenge() -> PasskeyRegistrationChallenge:
    return PasskeyRegistrationChallenge(challenge=secrets.token_urlsafe(32))
