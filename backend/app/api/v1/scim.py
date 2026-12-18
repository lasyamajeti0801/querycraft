"""SCIM 2.0 enterprise user provisioning endpoints (pending IdP integration review)."""
from fastapi import APIRouter

router = APIRouter(prefix="/scim/v2", tags=["SCIM"])


@router.get("/ServiceProviderConfig")
def service_provider_config():
    return {"schemas": ["urn:ietf:params:scim:schemas:core:2.0:ServiceProviderConfig"], "patch": {"supported": True}}
