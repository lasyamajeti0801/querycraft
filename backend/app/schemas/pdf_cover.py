"""Customizable branded PDF cover metadata schema (pending brand assets)."""
from pydantic import BaseModel


class PdfCoverTemplate(BaseModel):
    company_name: str = "QueryCraft Enterprise"
    accent_hex: str = "#4f46e5"
    confidentiality_footer: str = "Confidential — Internal Analytics"
