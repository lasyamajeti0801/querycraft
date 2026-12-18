"""Enterprise OIDC / OAuth2 SSO adapter (pending IdP configuration review)."""
from urllib.parse import urlencode


def build_oidc_authorize_url(issuer_auth_endpoint: str, client_id: str, redirect_uri: str, state: str) -> str:
    params = urlencode({
        "client_id": client_id,
        "response_type": "code",
        "scope": "openid profile email",
        "redirect_uri": redirect_uri,
        "state": state,
    })
    return f"{issuer_auth_endpoint}?{params}"
