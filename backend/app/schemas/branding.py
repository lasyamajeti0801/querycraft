"""Custom workspace branding and domain verification model helpers (pending review)."""
from pydantic import BaseModel


class WorkspaceBrandingConfig(BaseModel):
    primary_color: str = "#4f46e5"
    logo_url: str = ""
    custom_domain: str = ""
    domain_verified: bool = False
